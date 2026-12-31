(* FLAGS BYTECODE -g *)
let[@inline never] callstack () = Printexc.raw_backtrace_length (Printexc.get_callstack 100)

let[@inline never] f () =
  try
    try
      try let n = callstack () in Sys.opaque_identity n with Not_found -> 1
    with Exit -> 2
  with End_of_file -> 3

let () = print_int (f ())
