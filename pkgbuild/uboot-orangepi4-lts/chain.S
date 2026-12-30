// SPDX-License-Identifier: GPL-2.0-or-later
// One-way AArch64 Linux Image entry for this one non-PI U-Boot proper.
// Expected RAM bank base 0x00200000, entry 0x007ff000. No stack or DRAM setup.
.section .text
.global _start
_start:
    b check
    .word 0
    .quad 0x5ff000
    .quad image_end - _start
    .quad 0
    .quad 0, 0, 0
    .ascii "ARM\x64"
    .word 0
check:
    adr x9, proper
    mov x10, #0x800000
    cmp x9, x10
    b.ne stop
    mrs x11, CurrentEL
    cmp x11, #8
    b.ne stop
    msr daifset, #0xf
    mrs x11, sctlr_el2
    tbnz x11, #0, stop
    tbnz x11, #2, stop
    tbnz x11, #12, stop
    tbnz x11, #25, stop
    dsb sy
    ic iallu
    dsb sy
    isb
    mov x0, xzr
    mov x1, xzr
    mov x2, xzr
    mov x3, xzr
    mov x30, xzr
    b proper
stop:
    wfe
    b stop
    .org 0x1000
proper:
    .incbin "obj/u-boot.bin"
image_end:
