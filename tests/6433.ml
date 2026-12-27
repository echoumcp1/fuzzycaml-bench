type cell = { mutable v : int; flag : int Atomic.t }
let n = 300_000
let[@inline never] check c =
  let a = c.v in
  if Atomic.get c.flag = 1 then (if c.v = 1 then 1 else 2 + a) else 0
let () =
  let bad = ref 0 in
  for _ = 1 to 10 do
    let cells = Array.init n (fun _ -> { v = 0; flag = Atomic.make 0 }) in
    let d = (Domain.spawn [@alert "-all"]) (Obj.magic (fun () ->
      for i = 0 to n - 1 do
        let c = Array.unsafe_get cells i in
        c.v <- 1; Atomic.set c.flag 1
      done) : unit -> unit) in
    for i = 0 to n - 1 do
      let c = cells.(i) in
      let r = ref 0 in
      while !r = 0 do r := check c done;
      if !r <> 1 then incr bad
    done;
    (Domain.join [@alert "-all"]) d
  done;
  print_endline (if !bad = 0 then "ok" else "stale read")
