type n = { flt : float#; n : n option }
let rec n = let rec inner = { flt = #0.; n = Some n } in inner
let () = print_endline (match n.n with Some m -> string_of_bool (m == n) | None -> "none")
