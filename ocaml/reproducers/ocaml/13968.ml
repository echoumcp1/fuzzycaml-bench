(* TEST *)

(* #13931 *)

let f a =
  let rec x =
    let rec y = Some a in y
  in x

let () = print_endline (match f 1 with Some 1 -> "ok" | _ -> "wrong")
