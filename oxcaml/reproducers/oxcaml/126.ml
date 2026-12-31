let f x init =
  let m = ref init in
  match
    for i = 0 to x do
      m := !m + i
    done
  with
  | () -> !m
  | exception _ -> 0

let () = Printf.printf "%d\n" (f (Sys.opaque_identity 4) 100)
