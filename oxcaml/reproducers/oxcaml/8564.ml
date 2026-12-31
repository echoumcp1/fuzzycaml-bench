(* FLAGS -extension layout_poly_alpha *)
module type S = sig val y : int end

let r =
  let module F (X : S @ static) (Y : S @ static) = struct let z = (10 * X.y) + Y.y end in
  let module P = F (struct let y = 1 end) in
  let module R = P (struct let y = 2 end) in
  R.z

let () = Printf.printf "%d\n" r
