type s = { mutable v : bool }
let flag = { v = false }
let[@inline never] loop flag n =
  let i = ref 0 in
  while !i < n && not flag.v do
    let r = stack_ (Some !i) in
    (match Sys.opaque_identity r with Some x -> i := x + 1 | None -> ())
  done;
  flag.v
let () =
  Sys.set_signal Sys.sigalrm (Sys.Signal_handle (fun _ -> flag.v <- true));
  ignore (Unix.setitimer Unix.ITIMER_REAL { Unix.it_interval = 0.; it_value = 0.05 });
  print_endline (if loop flag 3_000_000_000 then "handler ran" else "loop never polled")
