let literal : float iarray = [| |]
let from_runtime : float iarray = Iarray.init (Sys.opaque_identity 0) float_of_int

let () = Printf.printf "%d %d\n" (Obj.tag (Obj.repr literal)) (compare literal from_runtime)
