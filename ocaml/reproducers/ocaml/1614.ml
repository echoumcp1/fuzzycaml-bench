let[@inline never] test a b =
  let z = a + b and w = a * b in
  let rec f x n = if n = 0 then x + a else g (x + 1) (n - 1)
  and g y n = if n = 0 then y * z else f (y + w) (n - 1) in
  (f [@inlined]) a 3 + (g [@inlined]) b 4
let[@inline never] spec h a b =
  let z = a + b and w = a * b in
  let rec f k x n = if n = 0 then k x else g k (x + 1) (n - 1)
  and g k y n = if n = 0 then k (y * z) else f k (y + w) (n - 1) in
  (f [@specialised]) (fun x -> x + a) a 3 + (g [@specialised]) (fun x -> x - b) b 4 + f h a 5
let () = print_int (test 2 3); print_char ' '; print_int (spec succ 2 3)
