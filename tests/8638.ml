(* FLAGS -extension layouts_beta -extension simd_beta *)
external len : ('a : any mod separable). 'a array -> int = "%array_length" [@@layout_poly]
let[@inline never] f (x : #(#(int32x4# * int32x4#) * int64_u) array) = len x
let () = print_int (f (Obj.magic (Array.make 10 0)))
