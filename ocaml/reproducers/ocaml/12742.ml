(* FLAGS -runtime-variant d *)
(* FLAGS BYTECODE -runtime-variant d *)
let () = Gc.set { (Gc.get ()) with verbose = 0 }
let () =
  let samples = ref 0 in
  let tracker = { Gc.Memprof.null_tracker with alloc_minor = (fun _ -> incr samples; None) } in
  let _ = Gc.Memprof.start ~sampling_rate:1. ~callstack_size:0 tracker in
  for i = 1 to 100 do ignore (Sys.opaque_identity (ref i)) done;
  Gc.Memprof.stop ();
  print_int !samples
