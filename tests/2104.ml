module rec N : sig val h : int -> int end = struct
  let mf = M.f
  let h n = mf #7. n
end
and M : sig val f : float# -> int -> int end = struct
  let f x n = int_of_float (Stdlib_upstream_compatible.Float_u.to_float x) + n
end
let () = print_int (N.h 4)
