#include <stdlib.h>
#include <unistd.h>
#include <dlfcn.h>
#include <stdbool.h>
#include <string.h>

static long allocs = 0;
static long frees = 0;
static bool stop = false;


static unsigned int mem_checker_count_char(char *str, char c)
{
    unsigned int count = 0;

    for (unsigned int i = 0; str[i]; i++)
    {
        if (str[i] == c)
            count++;
    }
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
        elem = strtok(NULL, " - ");
        if (i >= elem_count)
        {
            write(1, "Invalid MALLOC_NUKER_TARGETS", 29);
            free(indexes);
            exit(1);
        }
    }
    indexes[elem_count - 1] = 0;
    return (indexes);
}

static bool mem_checker_contains(unsigned long *indexes, unsigned long index)
{
    while (*indexes)
    {
        if (*indexes == index)
            return (true);
        indexes++;
    }
    return (false);
}

void *malloc(size_t size)
{
    void * (*realfunc)(size_t size) = (void *(*)(size_t size))(dlsym (RTLD_NEXT, "malloc"));
    static unsigned long *list = NULL;

    write(2, "malloc-nuker-malloc\n", 21);
    if (!list)
        list = mem_checker_parse_list(realfunc);

    if (stop || mem_checker_contains(list, allocs))
    {
        char *stop_after_fail = getenv("MALLOC_NUKER_STOP_AFTER_FAIL");
        if (stop_after_fail)
            stop = true;
        allocs++;
        return (NULL);
    }
    void *adress = realfunc(size);
    allocs++;
    return (adress);
}


void free(void *ptr)
{
    void (*realfunc)(void *ptr) = (void (*)(void *ptr))(dlsym (RTLD_NEXT, "free"));
    write(2, "malloc-nuker-free\n", 19);

    realfunc(ptr);
    frees++;
}
