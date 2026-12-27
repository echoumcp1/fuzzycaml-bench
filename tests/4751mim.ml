(* FILE foo.ml -O3 -flambda2-match-in-match -flambda2-expert-cont-specialization-threshold 200 *)
type t = Tagged of string * string
type error = Lazy of (unit -> t) | Foo of t
let create ?strict tag x msg_of_x =
  match strict with
  | None -> Lazy (fun () -> Tagged (tag, msg_of_x x))
  | Some () -> Foo (Tagged (tag, (msg_of_x x)))
let show = function Lazy f -> (match f () with Tagged (a, b) -> "lazy " ^ a ^ b) | Foo (Tagged (a, b)) -> a ^ b
(* FILE prog.ml -O3 -flambda2-match-in-match -flambda2-expert-cont-specialization-threshold 200 *)
let msg_of s = s
let[@inline never] fail stdout stderr =
  let[@inline] nonempty s =
    match (String.trim [@inlined never]) s with "" -> None | _ -> Some "foo"
  in
  let stdout = nonempty stdout in
  let stderr = nonempty stderr in
  let maybe tag x msg_of = Option.map (fun x -> Foo.create tag x msg_of) x in
  [ maybe "stdout" stdout msg_of; maybe "stderr" stderr msg_of ]
let () = List.iter (function Some e -> print_endline (Foo.show e) | None -> print_endline "none") (fail "a" " ")
