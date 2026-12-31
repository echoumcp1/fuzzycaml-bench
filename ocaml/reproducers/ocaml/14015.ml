(* Demarshaling stops with an exception in the middle of a value, and the GC runs while the runtime makes it. *)
let () =
  Gc.set { (Gc.get ()) with minor_heap_size = 256 };
  let good = Marshal.to_bytes (List.init 20 (fun i -> Some (string_of_int i))) [] in
  let n = ref 0 in
  for i = 1 to 200_000 do
    ignore (Sys.opaque_identity (List.init (i mod 17) string_of_int));
    let bad = Bytes.copy good in
    Bytes.set bad (Marshal.header_size + 10 + (i mod (Bytes.length good - Marshal.header_size - 10))) '\x14';
    match (Marshal.from_bytes bad 0 : Obj.t) with
    | _ -> ()
    | exception _ -> incr n
  done;
  print_string (if !n > 0 then "ok" else "no failure")
