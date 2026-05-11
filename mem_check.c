#define _GNU_SOURCE
#include <stdlib.h>
#include <unistd.h>
#include <dlfcn.h>
#include <stdbool.h>
#include <string.h>
#include <execinfo.h>

static long allocs = 0;
static long frees = 0;
static bool stop = false;
static bool pause_checker = false;

// Source - https://stackoverflow.com/a/54365144
// Posted by Ciro Santilli OurBigBook.com, modified by community. See post 'Timeline' for change history
// Retrieved 2026-05-11, License - CC BY-SA 4.0
void print_stacktrace(void) {
    pause_checker = true;
    size_t size;
    void *array[4096];
    size = backtrace(array, 4096);
    backtrace_symbols_fd(array, size, STDERR_FILENO);
    pause_checker = false;
}

static unsigned int mem_checker_count_char(char *str, char c)
{
    unsigned int count = 0;

    for (unsigned int i = 0; str[i]; i++)
    {
        if (str[i] == c)
            count++;
    }
    return (count);
}

static unsigned long *mem_checker_parse_list(void *(*real_malloc)(size_t size))
{
    char *targets = getenv("MALLOC_NUKER_TARGETS");
    if (!targets)
    {
        write(1, "Malloc Nuker needs MALLOC_NUKER_TARGETS to be defined!\n", 56);
        exit(1);
    }

    unsigned int elem_count = mem_checker_count_char(targets, ',') + 2;
    char *elem = strtok(targets, ",");
    unsigned long *indexes = real_malloc(elem_count * sizeof(unsigned long));
    unsigned int i = 0;
    while (elem != NULL)
    {
        indexes[i] = atol(elem);
        elem = strtok(NULL, ",");
        if (i >= elem_count)
        {
            write(1, "Invalid MALLOC_NUKER_TARGETS", 29);
            free(indexes);
            exit(1);
        }
        i++;
    }
    indexes[elem_count - 1] = 0;
    return (indexes);
}

static bool mem_checker_contains(unsigned long *indexes, unsigned long index)
{
    unsigned int i = 0;

    while (indexes[i])
    {
        if (indexes[i] == index)
            return (true);
        i++;
    }
    return (false);
}

void *malloc(size_t size)
{
    void * (*realfunc)(size_t size) = (void *(*)(size_t size))(dlsym (RTLD_NEXT, "malloc"));

    if (pause_checker)
        return (realfunc(size));

    static unsigned long *list = NULL;
    void *adress = NULL;

    if (!list)
        list = mem_checker_parse_list(realfunc);
    
    write(2, "malloc-nuker-malloc-marker\n", 28);

    if (stop || mem_checker_contains(list, allocs))
    {
        char *stop_after_fail = getenv("MALLOC_NUKER_STOP_AFTER_FAIL");
        if (stop_after_fail)
            stop = true;
        allocs++;
        write(2, "malloc-nuker-malloc-trace-start\n", 33);
        print_stacktrace();
        write(2, "malloc-nuker-malloc-trace-end\n", 31);
        return (NULL);
    }
    adress = realfunc(size);
    allocs++;
    return (adress);
}


void free(void *ptr)
{
    void (*realfunc)(void *ptr) = (void (*)(void *ptr))(dlsym (RTLD_NEXT, "free"));
    if (pause_checker)
    {
        realfunc(ptr);
        return ;
    }

    write(2, "malloc-nuker-free\n", 19);

    realfunc(ptr);
    frees++;
}
