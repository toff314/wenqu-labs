#include <stdio.h>
#include <signal.h>
#include <unistd.h>

static volatile sig_atomic_t got = 0;
static void on_term(int s){ got = 1; }

int main(void){
    sigset_t cur; sigprocmask(SIG_SETMASK, NULL, &cur);
    printf("[app %d] started pid=%d ppid=%d SIGTERM_blocked=%d\n",
           getpid(), getpid(), getppid(), sigismember(&cur, SIGTERM)); fflush(stdout);
    struct sigaction sa; sa.sa_handler = on_term;
    sigemptyset(&sa.sa_mask); sa.sa_flags = 0;
    sigaction(SIGTERM, &sa, NULL);
    while(!got){ usleep(100000); }
    printf("[app %d] GOT SIGTERM -> graceful\n", getpid()); fflush(stdout);
    usleep(300000);
    printf("[app %d] graceful done\n", getpid()); fflush(stdout);
    return 0;
}
