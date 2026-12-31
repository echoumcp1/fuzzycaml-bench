let[@inline] f ?(x = 1) y = x + y
let g ?(x = 1) y = x * y [@@inline]
let () = print_int (f 2 + f ~x:3 4 + g 5)
