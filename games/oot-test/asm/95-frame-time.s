// Keep the game's simulation clock in step with the present interval.
// The game divides its 60 (or 30) Hz base by its chosen frame rate and
// advances its clock once per rendered frame. A runtime FPS limit can hold
// that frame for two or three refreshes, leaving subtitles behind audio.
// Multiply the time step by max(1, interval * game_rate / 60).
// The interval word is supplied by the runtime's Frame rate setting.
// x11, x12, s2 and s3 are free at this site; the original division is kept.

//! base = 0x130
//! scene_size = cave+0x128 0x0 0x0 interval Frame rate: the least present interval the FPS limit asks for
//! patch = main+0x6e6cc4 0x1e201828 b:{fps} Frame rate: time step follows the FPS limit
    .text
    .p2align 4
fps:
    fdiv    s8, s1, s0
    ldr     w11, fps - 8
    ucvtf   s2, w11
    fmul    s2, s2, s0
    mov     w12, #0x42700000
    fmov    s3, w12
    fdiv    s2, s2, s3
    mov     w12, #0x3f800000
    fmov    s3, w12
    fcmp    s2, s3
    fcsel   s2, s3, s2, mi
    fmul    s8, s8, s2
    b       main_6e6cc8
