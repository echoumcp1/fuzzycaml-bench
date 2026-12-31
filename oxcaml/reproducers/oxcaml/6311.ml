(* FLAGS -regalloc ls *)
type a = #(int * int * int * int * int * int * int * int)
type b = #(a * a * a * a * a * a * a * a)
type c = #(b * b * b * b * b * b * b * b)
type d = #(c * c * c * c * c * c * c * c)
type e = #(d * d * d)
let[@inline never] r (x : int) : e =
  let a = #(x, x, x, x, x, x, x, x) in
  let b = #(a, a, a, a, a, a, a, a) in
  let c = #(b, b, b, b, b, b, b, b) in
  let d = #(c, c, c, c, c, c, c, c) in
  #(d, d, d)
let[@inline never] f x =
  let #(#(_, _, _, _, _, _, _, #(_, _, _, _, _, _, _, #(_, _, _, _, _, _, _, #(_, _, _, _, _, _, _, z)))), _, _) = r x in
  z + 1
let () = print_int (f (Sys.opaque_identity 3))
