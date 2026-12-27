type t = #(int * #(int * int))
external get : ('a : any mod non_null separable). 'a array -> int -> 'a = "%array_safe_get" [@@layout_poly]
external set : ('a : any mod non_null separable). 'a array -> int -> 'a -> unit = "%array_safe_set" [@@layout_poly]
let[@inline never] read (a : t array) i : t = get a i
let[@inline never] write (a : t array) i (x : t) = set a i x
let () =
  let a : t array = [| #(1, #(2, 3)); #(4, #(5, 6)); #(7, #(8, 9)) |] in
  let #(x, #(y, z)) = read a (Sys.opaque_identity 1) in
  Printf.printf "%d %d %d\n" x y z;
  write a (Sys.opaque_identity 2) #(10, #(11, 12));
  for i = 0 to 2 do
    let #(x, #(y, z)) = read a i in
    Printf.printf "%d %d %d\n" x y z
  done
