; Hangul cell drawer, bank 0x1D at $8000 (plan 2.2/2.6, addendum C1/C3/C4).
; In:  E = lead (0xE0-0xE3), D = second byte (0x10-0xFF), C = attribute byte.
; Does: cursor ($C1E3) += 2 like the ASCII path; uploads the 8x16 glyph into the cell's
;       two slot tiles; writes the two nametable words (upper row = cursor - 0x40).
; Slots: cell k (line*14 + column) -> tiles 0xC8+2k (upper) and 0xC9+2k (lower).
; Every VDP bundle (address + data) runs with interrupts off; data writes are spaced
; at least as far apart as the original writer 0x6957.
; Clobbers AF, BC, DE, HL (the bridge saves BC and HL).
        .module draw
        .globl  draw
        .globl  wrap

CURSOR   = 0xc1e3               ; VDP write address of the last drawn cell (0x4000 flag set)
BORDER   = 0x83f8               ; 8 B: rows 0-1 of tile 0x10B (planar), written by the builder
GLYPHS   = 0x8400               ; 16 B per glyph, 1bpp rows 0-15
VDP_DATA = 0xbe
VDP_CTRL = 0xbf
LINE2_T  = 0xe4                 ; first upper slot tile of line 2

        .area   DRAW (ABS)
        .org    0x8000
draw:
        ld      hl, (CURSOR)
        inc     hl
        inc     hl
        ld      (CURSOR), hl
        ; B = upper slot tile = (L & 0x3F) + 0xB2, + 0x1C on line 2 (L bit 7)
        ld      a, l
        and     #0x3f
        add     a, #0xb2
        bit     7, l
        jr      z, 1$
        add     a, #0x1c
1$:     ld      b, a
        ; HL = GLYPHS + ((E - 0xE0) * 240 + (D - 0x10)) * 16
        ld      a, d
        sub     #0x10
        ld      l, a
        ld      h, #0
        add     hl, hl
        add     hl, hl
        add     hl, hl
        add     hl, hl
        ld      a, e
        sub     #0xe0
        ld      e, a
        add     a, a
        add     a, a
        add     a, a
        add     a, a
        sub     e               ; (E - 0xE0) * 15 = high byte of (E - 0xE0) * 3840
        add     a, #>GLYPHS
        add     a, h
        ld      h, a
        push    bc              ; B = upper tile, C = attribute
        ; upper tile
        ld      a, b
        di
        call    set_tile
        ld      a, b
        cp      #LINE2_T
        ld      b, #8
        jr      nc, 2$
        push    hl              ; line 1: rows 0-1 = window top border
        ld      hl, #BORDER
        call    put_raw
        pop     hl
        inc     hl
        inc     hl
        ld      b, #6
2$:     call    put_rows
        ei
        ; lower tile
        pop     bc
        push    bc
        ld      a, b
        inc     a
        di
        call    set_tile
        ld      b, #8
        call    put_rows
        ei
        ; nametable words: lower at cursor, upper one row above
        pop     bc
        ld      hl, (CURSOR)
        ld      a, b
        inc     a
        call    wrap
        ld      hl, (CURSOR)
        ld      de, #-0x40
        add     hl, de
        ld      a, b
        jp      wrap

; Set the VDP write address to tile A * 32.
set_tile:
        push    hl
        ld      l, a
        ld      h, #0
        add     hl, hl
        add     hl, hl
        add     hl, hl
        add     hl, hl
        add     hl, hl
        ld      a, l
        out     (VDP_CTRL), a
        ld      a, h
        or      #0x40
        out     (VDP_CTRL), a
        pop     hl
        ret

; Write B glyph rows from HL as 2-colour planar rows: ink, 0, ~ink, 0 (font colours 1/4).
put_rows:
        ld      a, (hl)
        inc     hl
        push    af
        call    out_slow
        xor     a
        call    out_slow
        pop     af
        cpl
        call    out_slow
        xor     a
        call    out_slow
        djnz    put_rows
        ret

; Write B raw bytes from HL.
put_raw:
        ld      a, (hl)
        inc     hl
        call    out_slow
        djnz    put_raw
        ret

; One data write, then the same padding as 0x6957 (PUSH IX / POP IX).
out_slow:
        out     (VDP_DATA), a
        push    ix
        pop     ix
        ret
