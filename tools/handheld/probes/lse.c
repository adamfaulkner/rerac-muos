// Deliberate negative probe only. This instruction must fail on the A53 runner.
#include <stdio.h>
#include <signal.h>
#include <unistd.h>

static void rejected_lse(int signal_number) {
    static const char message[] = "lse-sigill\n";
    (void)write(STDOUT_FILENO, message, sizeof(message) - 1);
    _exit(128 + signal_number);
}

int main(void) {
    struct sigaction action = {.sa_handler = rejected_lse};
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGILL, &action, NULL)) return 3;
    unsigned word = 0, previous;
    puts("lse-probe-start");
    fflush(stdout);
    __asm__ volatile("ldadd %w[input], %w[output], [%[address]]"
        : [output] "=r"(previous)
        : [input] "r"(1U), [address] "r"(&word) : "memory");
    puts("lse-wrongly-executed");
    return (int)previous;
}
