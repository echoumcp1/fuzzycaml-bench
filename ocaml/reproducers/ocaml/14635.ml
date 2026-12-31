let () =
  let empty = Float.Array.sub (Float.Array.make 3 1.) 0 0 in
  print_string (if empty = Float.Array.create 0 then "equal" else "not equal")
