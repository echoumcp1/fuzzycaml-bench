(* The index does not fit in 32 bits, so the address of the byte is computed in a register. *)
let[@inline never] f b =
  let x = Bytes.unsafe_get b 0x8000_0000 in
  let r = ref x in
  let y = Bytes.unsafe_get b 0x8000_0000 in
  (r, y)

let[@inline never] make () =
  let b = Bytes.create 0x8000_0010 in
  Bytes.set b 0x8000_0000 'A';
  b

let collect _ = Gc.full_major (); None

let () =
  let b = make () in
  let tracker = { Gc.Memprof.null_tracker with alloc_minor = collect } in
  let _ = Gc.Memprof.start ~sampling_rate:1.0 ~callstack_size:0 tracker in
  let r, y = f b in
  Gc.Memprof.stop ();
  Printf.printf "%C %C\n" !r y
