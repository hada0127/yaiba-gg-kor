; Hangul bridge inside the dialogue renderer (bank 1, slot 1; plan 2.6, addendum C).
; Free ranges (docs/text-engine.md section 1): 0x6e1b-0x6e26 (12 B) and 0x6e2f-0x6e51 (35 B).
; Kept: 0x6e17-0x6e1a  CP 0xA6 / JR C,0x6e27  (ASCII still reaches 0x6e27).
; Entry at 0x6e1b: A = lead byte (0xE0-0xFF), HL -> lead byte, B = per-char delay,
; C = attribute (8), text bank in slot 2.
; Exit to 0x6e91 (delay / fast-path logic) with HL past the pair, BC unchanged, text bank mapped.
; Text bank = 0x1F (addendum D5: pointer table + strings moved there; renderer operands 0x6df1/0x6dfd agree).
        .module bridge
        .globl  draw
        .globl  wrap

BANK_SHADOW = 0xdcbe            ; IRQ restores slot 2 from here
SLOT2       = 0xffff
TEXT_BANK   = 0x1f
BODY_BANK   = 0x1d
DELAY       = 0x6e91
VDP_WORD    = 0x6957            ; original: write word (A low, C high) at VDP address HL

        .area   BRIDGE1 (ABS)
        .org    0x6e1b
hangul:
        ld      e, a            ; E = lead
        inc     hl
        ld      d, (hl)         ; D = second byte (pair consumed at once)
        push    hl
        push    bc
        ld      a, #BODY_BANK
        ld      (BANK_SHADOW), a
        jr      hangul2

        .area   BRIDGE2 (ABS)
        .org    0x6e2f
hangul2:
        ld      (SLOT2), a
        call    draw
        pop     bc
        pop     hl
        ld      a, #TEXT_BANK
        ld      (BANK_SHADOW), a
        ld      (SLOT2), a
        inc     hl              ; past the second byte
        jp      DELAY

; ASCII/space word write with interrupts off (addendum C4); replaces CALL 0x6957 at 0x6e5b.
wrap:
        di
        call    VDP_WORD
        ei
        ret

        .area   ASCII_CALL (ABS)
        .org    0x6e5c          ; operand of CALL 0x6957 at 0x6e5b (original bytes 57 69)
        .dw     wrap
