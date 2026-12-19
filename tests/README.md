# Tests

Host tests for the runtime helpers, profile/config parsing, shader tools and
model checks. They run on the PC and do not need a Switch or game dump.

## Running

From the repository root, with a host C compiler (`cc`) and Python 3:

```bash
python3 -I -m unittest discover -s tests -p "test_*.py" -v
```

The last local run (on the development checkout before packaging) executed
151 tests successfully, with 25 skips for optional dependencies that were not
installed (Unicorn, qemu-aarch64, aarch64-linux-gnu-gcc and the separately
built patched uam). Tests that need a missing optional tool skip cleanly.

## Layout

| Pattern / file | Focus |
|---|---|
| `test_mesh_batch.py`, `mesh_batch.c`, `test_mesh_direct.py`, `test_mesh_hidden.py`, `test_mesh_switches.py`, `test_task_direct.py` | Model-GPU checks for emulated mesh/task shaders, batching, culling, hidden-vertex and condition paths |
| `test_config_switches.py`, `config_switches.c` | Runtime/profile configuration parser and invalid-line handling |
| `test_long_frames.py`, `test_status_locks.py` | Caller priority, readback caching, long-frame diagnostics and lock ordering |
| `test_cube_faces.py`, `test_flow_half.py`, `test_fog_grid.py`, `test_draw_table.py`, `test_queue_times.py` | Engine timing/optimization helpers and frame pacing |
| `test_gmem_*.py`, `test_slotmap.py`, `test_spanset.py`, `test_staledesc.py` | Global memory mapping/cache, slot/span maps and descriptor lifetime |
| `test_compute_ring.py`, `test_packcard.py`, `test_packstore.py`, `test_readback_cached.py`, `caller_priority.c`, `wait_timeline.c` | Compute ring, pack card/store, cached readbacks, caller priority and long-frame model |
| `test_casp_registers.py`, `test_pacga.py`, `rewrite_casp_aarch64.c`, `rewrite_pacga_aarch64.c` | AArch64 rewrite/PAC/register handling (requires simulator/cross tools) |
| `test_section_fault.py`, `section_fault_aarch64.c` | Fault handling in preemption-free sections (requires cross compiler + qemu-aarch64) |
| `test_rawflat.py`, `test_flat_raw.py`, `test_mesh_probe.py`, `test_shader_dictionaries.py`, `test_shextract_loose.py`, `test_texbind.py`, `test_uam_global.py` | Shader extraction/translation/rebuild tools and shader dictionary logic |
| `test_zbic_preparation.py` | ZBIC/NUP preparation helpers |
| `packcard/`, `section_fault/` | Minimal stub headers used by host compilations |

## Notes

- Tests compile small host programs into temporary folders under sanitizers
  (`-fsanitize=address,undefined`); `cc` must be on `PATH`.
- Never add game dumps, keys, generated packs or local paths to `tests/`.
- The portable embedded repository omits `tests/` to keep the release lean;
  the full source repository includes it.
