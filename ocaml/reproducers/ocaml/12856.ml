(* The writer sets [data] before [flag]. So a reader that sees [flag] set must see the new [data] after it. *)
let[@inline never] read data flag =
  let before = !data in
  let seen = Atomic.get flag in
  let after = !data in
  before, seen, after

let () =
  let rounds = 2_000 in
  let cells = Array.init rounds (fun _ -> ref 0, Atomic.make 0) in
  let turn = Atomic.make (-1) in
  let writer = Domain.spawn (fun () ->
    for i = 0 to rounds - 1 do
      while Atomic.get turn < i do Domain.cpu_relax () done;
      for _ = 1 to i mod 100 do ignore (Sys.opaque_identity i) done;
      let data, flag = cells.(i) in
      data := 1;
      Atomic.set flag 1
    done) in
  let stale = ref 0 in
  for i = 0 to rounds - 1 do
    let data, flag = cells.(i) in
    Atomic.set turn i;
    let seen = ref 0 in
    while !seen = 0 do
      let _, s, after = read data flag in
      seen := s;
      if s = 1 && after = 0 then incr stale
    done
  done;
  Domain.join writer;
  print_endline (if !stale = 0 then "ok" else "stale read")
