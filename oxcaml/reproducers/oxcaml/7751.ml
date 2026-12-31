type ('a : bits64) c = C of { l : 'a } [@@unboxed]
external box_int64 : int64_u -> int64 = "%box_int64"
let[@inline never] proj (C { l } : int64_u c) = l
let[@inline never] proj2 (x : int64_u c) = match x with C r -> r.l
let v = box_int64 (match C { l = #42L } with C { l } -> l)
let v' = box_int64 (match C { l = #42L } with C r -> r.l)
let () = Printf.printf "%Ld %Ld %Ld %Ld\n" v v' (box_int64 (proj (C { l = #7L }))) (box_int64 (proj2 (C { l = #8L })))
