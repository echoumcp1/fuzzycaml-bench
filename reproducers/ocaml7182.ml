module rec M : sig
  external id : int -> int = "%identity"
  val f : int -> int
  val g : int -> string
end = struct
  external id : int -> int = "%identity"
  let f x = if x = 0 then 0 else N.h (x - 1)
  let g x = string_of_int (f x + 1)
end
and N : sig val h : int -> int end = struct let h x = M.f (M.id x) + 1 end
let () = print_int (M.f 5); print_string (M.g 4)
