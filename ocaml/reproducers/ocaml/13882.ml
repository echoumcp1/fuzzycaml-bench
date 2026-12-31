let a () = print_string "A"
let b () = print_string "B"
let id () = ()

let () = let f = ref id in (a (); !f) (b ())

let f = ref a
let () = !f (f := b)
