(* FLAGS BYTECODE -runtime-variant d *)
(* No handler takes the effect. The GC can run while the runtime makes the exception. *)
open Effect
open Effect.Deep
type _ Effect.t += E : int -> int Effect.t

let () =
  Gc.set { (Gc.get ()) with verbose = 0 };
  Gc.set { (Gc.get ()) with minor_heap_size = 256 };
  let n = ref 0 in
  for i = 1 to 20_000 do
    ignore (Sys.opaque_identity (Array.make (i mod 17) i));
    match try_with (fun () -> perform (E i)) () { effc = fun _ -> None } with
    | _ -> ()
    | exception Unhandled (E j) when i = j -> incr n
  done;
  print_int !n
