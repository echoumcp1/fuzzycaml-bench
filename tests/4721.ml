(* FLAGS -extension layouts_beta *)
let[@inline never] f (x : char#) = match x with #'a' -> 1 | #'z' -> 3 | _ -> 2
let[@inline never] c () = #'z'
let () = print_int (f (c ())); print_int (f #'a')
