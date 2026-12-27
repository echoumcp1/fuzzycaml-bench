external box : int32_u -> int32 = "%box_int32"
external get : int32_u array -> int -> int32_u = "%array_safe_get"
let[@inline never] dynamic x y : int32_u array = [| x; y; #3l |]
let constant : int32_u array = [| -#1l; #2l; -#3l; -#4l |]
let show a n = for i = 0 to n - 1 do Printf.printf "%ld " (box (get a i)) done; print_newline ()
let () =
  show (dynamic (Sys.opaque_identity (-#5l)) #6l) 3;
  show constant 4
