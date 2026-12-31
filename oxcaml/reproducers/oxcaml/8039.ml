(* FLAGS -extension layout_poly_alpha *)
module type Id = sig val id : layout_ l. ('a : l). 'a -> 'a end
module type S = sig val y : int end

let r =
  let module F (X : S @ static) = struct let z = X.y + 1 let w = 5 end in
  let module G : functor (X : sig val x : int val y : int end @ static) -> sig val z : int end = F in
  let module R = G (struct let x = 10 let y = 1 end) in
  R.z

let () = Printf.printf "%d\n" r
