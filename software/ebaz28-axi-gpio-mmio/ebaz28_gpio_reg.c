#define _POSIX_C_SOURCE 200809L
/*
 * EBAZ-28: two-bit Xilinx AXI GPIO MMIO smoke-test.
 * This uses the *standard* Xilinx AXI GPIO DATA/TRI registers, not a custom
 * LED controller. It never reads output DATA as a latch/acknowledgement.
 *
 * DRY-RUN/SELF-TEST by default. Access to /dev/mem is hard-gated and
 * allowed ONLY after a new verified PL + matching test DTB have cold-booted.
 * Never run --execute on the factory EBAZ4205 bitstream.
 *
 * Build: gcc -std=c11 -O2 -Wall -Wextra -Wpedantic -Werror -o ebaz28_gpio_reg ebaz28_gpio_reg.c
 */
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/types.h>
#include <unistd.h>

#define EBAZ28_GPIO_BASE 0x41200000UL
#define EBAZ28_GPIO_MASK 3u
#define GPIO_DATA_IDX 0u /* offset 0x00 */
#define GPIO_TRI_IDX  1u /* offset 0x04 */
#define DT_COMPAT_PATH "/proc/device-tree/amba_pl/gpio@41200000/compatible"
#define DT_EXPECTED_COMPAT "xlnx,xps-gpio-1.00.a"

static void usage(const char *argv0)
{
    fprintf(stderr,
        "Usage:\n"
        "  %s --self-test\n"
        "  %s --plan <0..3>\n"
        "  %s --execute <0..3> --new-pl-verified --cold-boot-verified\n"
        "\n0=both ON; 1=red OFF/green ON; 2=red ON/green OFF; 3=both OFF.\n"
        "WARNING: --execute requires a NEW proven AXI GPIO IP at 0x41200000,\n"
        "test DTB, PS UART recovery, and verified safe fan cooling.\n"
        "Never execute on factory PL or simultaneously with a bound GPIO driver.\n",
        argv0, argv0, argv0);
}

static int parse_raw(const char *input, unsigned *value)
{
    char *end = NULL;
    unsigned long v;
    errno = 0;
    if (!input || !*input || input[0] == '-')
        return -1;
    v = strtoul(input, &end, 0);
    if (errno != 0 || end == input || *end != '\0' || v > EBAZ28_GPIO_MASK)
        return -1;
    *value = (unsigned)v;
    return 0;
}

static void write_gpio(volatile uint32_t *regs, unsigned value)
{
    /* Put the output data on the bus before enabling the output drivers. */
    regs[GPIO_DATA_IDX] = (uint32_t)(value & EBAZ28_GPIO_MASK);
    __sync_synchronize();
    regs[GPIO_TRI_IDX] = 0u; /* 0 = outputs */
    __sync_synchronize();
}

static void describe(unsigned raw)
{
    printf("EBAZ28 PLAN base=0x%08lX DATA=0x%08X TRI=0x00000000\n",
           EBAZ28_GPIO_BASE, raw);
    printf("  W14 red: %s; W13 green: %s (reference active-low mapping)\n",
           (raw & 1u) ? "OFF" : "ON", (raw & 2u) ? "OFF" : "ON");
}

static int self_test(void)
{
    volatile uint32_t mock[4];
    unsigned value;
    for (value = 0u; value < 4u; ++value) {
        mock[0] = 0xa5a5a5a5u;
        mock[1] = 0xffffffffu;
        mock[2] = 0xdeadbeefu;
        mock[3] = 0x12345678u;
        write_gpio(mock, value);
        if (mock[0] != value || mock[1] != 0u ||
            mock[2] != 0xdeadbeefu || mock[3] != 0x12345678u) {
            fputs("EBAZ28_MMIO_MOCK_TEST_FAIL\n", stderr);
            return 1;
        }
    }
    if (parse_raw("3", &value) || value != 3u ||
        parse_raw("4", &value) == 0 ||
        parse_raw("-1", &value) == 0 ||
        parse_raw("0x04", &value) == 0 ||
        parse_raw("foo", &value) == 0) {
        fputs("EBAZ28_MMIO_PARSER_TEST_FAIL\n", stderr);
        return 1;
    }
    puts("EBAZ28_MMIO_MOCK_TEST_PASS (NO HARDWARE ACCESSED)");
    return 0;
}

/* Safety precheck, not proof that hardware is actually installed. */
static int check_test_dt_compatible(void)
{
    char buf[128];
    ssize_t n;
    int fd = open(DT_COMPAT_PATH, O_RDONLY);
    if (fd < 0) {
        perror("STOP: separate EBAZ-28 test DT node absent");
        return -1;
    }
    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) {
        fputs("STOP: test DT compatible unreadable\n", stderr);
        return -1;
    }
    buf[n] = '\0';
    if (strcmp(buf, DT_EXPECTED_COMPAT) != 0) {
        fprintf(stderr, "STOP: DT compatible differs from %s\n", DT_EXPECTED_COMPAT);
        return -1;
    }
    return 0;
}

static int execute(unsigned raw)
{
    long page_size = sysconf(_SC_PAGESIZE);
    uintptr_t base = (uintptr_t)EBAZ28_GPIO_BASE;
    uintptr_t page_base;
    size_t page_offset;
    int fd;
    void *mapped;
    volatile uint32_t *regs;

    if (geteuid() != 0) {
        fputs("STOP: execution requires root, but only on a validated test image\n", stderr);
        return 1;
    }
    if (check_test_dt_compatible())
        return 1;
    if (page_size < 4096 || (page_size & (page_size - 1L))) {
        fputs("STOP: unsupported page size\n", stderr);
        return 1;
    }
    page_base = base & ~((uintptr_t)page_size - 1u);
    page_offset = (size_t)(base - page_base);
    if (page_offset + 8u > (size_t)page_size) {
        fputs("STOP: register window not within one page\n", stderr);
        return 1;
    }
    fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) {
        perror("STOP: unable to open /dev/mem");
        return 1;
    }
    mapped = mmap(NULL, (size_t)page_size, PROT_READ | PROT_WRITE,
                  MAP_SHARED, fd, (off_t)page_base);
    if (mapped == MAP_FAILED) {
        perror("STOP: cannot map AXI GPIO");
        close(fd);
        return 1;
    }
    regs = (volatile uint32_t *)((char *)mapped + page_offset);
    write_gpio(regs, raw);
    if (munmap(mapped, (size_t)page_size) != 0) {
        perror("warning: munmap");
        close(fd);
        return 1;
    }
    close(fd);
    puts("EBAZ28_MMIO_WRITE_ISSUED (NOT A PHYSICAL LED/AXI ACK)");
    return 0;
}

int main(int argc, char **argv)
{
    unsigned raw = 0;
    if (argc == 2 && strcmp(argv[1], "--self-test") == 0)
        return self_test();
    if (argc == 3 && strcmp(argv[1], "--plan") == 0 &&
        parse_raw(argv[2], &raw) == 0) {
        describe(raw);
        puts("EBAZ28_MMIO_PLAN_PASS (NO HARDWARE ACCESSED)");
        return 0;
    }
    if (argc == 5 && strcmp(argv[1], "--execute") == 0 &&
        parse_raw(argv[2], &raw) == 0 &&
        strcmp(argv[3], "--new-pl-verified") == 0 &&
        strcmp(argv[4], "--cold-boot-verified") == 0) {
        describe(raw);
        return execute(raw);
    }
    usage(argv[0]);
    return 2;
}
