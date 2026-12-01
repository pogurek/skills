/* Minimal Cortex-M startup: vector table and reset handler for every compiler the build supports.
 * Replace it with the vendor startup file of each device when one exists; the linker templates
 * provide the CMSIS-Core symbol names (__StackTop, __etext, __data_start__, ...) vendor files use.
 *
 * Origin: vector layout and symbol names follow CMSIS-Core startup_ARMCM33.c / startup_ARMCM7.c;
 * enabling CP10/CP11 in SCB->CPACR before any floating-point instruction follows CMSIS SystemInit.
 */
#include <stdint.h>

int main(void);
void Reset_Handler(void);
void Default_Handler(void);

/* Exception handlers: weak aliases of Default_Handler, overridden by defining a function of the
 * same name anywhere in the image. */
#define EMB_HANDLERS(X) \
    X(NMI_Handler) X(HardFault_Handler) X(MemManage_Handler) X(BusFault_Handler) X(UsageFault_Handler) \
    X(SVC_Handler) X(DebugMon_Handler) X(PendSV_Handler) X(SysTick_Handler)

#if defined(__ICCARM__)
#define EMB_DECLARE(name) void name(void);
EMB_HANDLERS(EMB_DECLARE)
#pragma weak NMI_Handler = Default_Handler
#pragma weak HardFault_Handler = Default_Handler
#pragma weak MemManage_Handler = Default_Handler
#pragma weak BusFault_Handler = Default_Handler
#pragma weak UsageFault_Handler = Default_Handler
#pragma weak SVC_Handler = Default_Handler
#pragma weak DebugMon_Handler = Default_Handler
#pragma weak PendSV_Handler = Default_Handler
#pragma weak SysTick_Handler = Default_Handler
#else
#define EMB_DECLARE(name) void name(void) __attribute__((weak, alias("Default_Handler")));
EMB_HANDLERS(EMB_DECLARE)
#endif

typedef void (*vector_t)(void);

#if defined(__ICCARM__)
/* IAR: __iar_program_start (cstartup) initialises data and calls main; CSTACK is the ICF block. */
#pragma language = extended
#pragma segment = "CSTACK"
extern void __iar_program_start(void);
#define EMB_STACK_TOP ((vector_t)__sfe("CSTACK"))
#define EMB_RESET __iar_program_start
#define EMB_VECTORS_ATTRIBUTE @ ".intvec"
#elif defined(__GNUC__)
extern uint32_t __StackTop;
#define EMB_STACK_TOP ((vector_t)(uintptr_t)&__StackTop)
#define EMB_RESET Reset_Handler
#define EMB_VECTORS_ATTRIBUTE __attribute__((section(".isr_vector"), used))
#else
#error "startup.c: no startup code for this compiler"
#endif

const vector_t __vector_table[16] EMB_VECTORS_ATTRIBUTE = {
    EMB_STACK_TOP,
    EMB_RESET,
    NMI_Handler,
    HardFault_Handler,
    MemManage_Handler,
    BusFault_Handler,
    UsageFault_Handler,
    0,
    0,
    0,
    0,
    SVC_Handler,
    DebugMon_Handler,
    0,
    PendSV_Handler,
    SysTick_Handler,
};

void Default_Handler(void)
{
    for (;;) {
    }
}

#if defined(__GNUC__) && !defined(__ICCARM__)
extern uint32_t __etext;
extern uint32_t __data_start__;
extern uint32_t __data_end__;
extern uint32_t __bss_start__;
extern uint32_t __bss_end__;

void Reset_Handler(void)
{
#if defined(__ARM_FP)
    /* SCB->CPACR: full access to CP10 and CP11 before the first floating-point instruction. */
    *(volatile uint32_t *)0xE000ED88u |= (0xFu << 20);
    __asm__ volatile("dsb\n\tisb" ::: "memory");
#endif
    uint32_t *source = &__etext;
    uint32_t *destination = &__data_start__;
    if (source != destination) {
        while (destination < &__data_end__) {
            *destination++ = *source++;
        }
    }
    for (destination = &__bss_start__; destination < &__bss_end__; ++destination) {
        *destination = 0u;
    }
    (void)main();
    for (;;) {
    }
}
#endif
