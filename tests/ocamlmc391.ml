let o = Sys.opaque_identity
let[@inline never] f (a : string list Atomic.t) n =
  let l = Atomic.get a in
  let m = ref [] in
  for i = 1 to n do m := o [ i ] :: (if i land 1023 = 0 then [] else !m) done;
  List.length !m + List.length l + String.length (List.hd l)
let () =
  let s = ref 0 in
  for i = 1 to 200 do
    let a = Atomic.make [ string_of_int i; "x" ] in
    s := !s + f a 20_000; Atomic.set a []
  done;
  Printf.printf "%d\n" !s
