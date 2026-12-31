let[@inline never] repeat a =
  let rec l =
    let [| x |] = a in
    x :: l
  in
  l

let () =
  match repeat [| 7 |] with
  | a :: b :: c :: _ -> Printf.printf "%d %d %d\n" a b c
  | _ -> print_endline "short list"
