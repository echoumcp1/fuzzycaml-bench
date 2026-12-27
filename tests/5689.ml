(* FLAGS -O3 -flambda2-match-in-match *)
(* [foo] is inlined at a call with one argument too many: the match in it returns
   to the continuation that applies the result to the last argument. *)
type t = A of int | B | C
let[@inline never] g n = n * 2
let[@inline never] twice x = x * 2
let[@inline never] next x = x + 1
let[@inline] foo t =
  let r = match t with A n -> g n | B -> g 1 | C -> g 7 in
  if r > 3 then twice else next
let[@inline never] f b x =
  let t = if b then A x else C in
  let y = x + 5 in
  foo t y - x
let[@inline never] h b x =
  let t = if b then A x else B in
  let e = try foo t x with Not_found -> x in
  e + (match t with A n -> n | B -> 3 | C -> 4)
let () = List.iter (fun (b, x) -> Printf.printf "%d %d " (f b x) (h b x)) [true, 1; true, 8; false, 1; false, 8]
