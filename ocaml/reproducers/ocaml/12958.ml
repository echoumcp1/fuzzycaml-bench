(* TEST *)

let[@tail_mod_cons] rec test_1 = function
  | [] -> []
  | hd :: tl ->
     try int_of_string hd :: (test_1[@tailcall false]) tl
     with Failure _ -> -1 :: (test_1[@tailcall true]) tl

let () =
  assert (test_1 ["1"; "2"; "foo"; "3"; "4"] = [1; 2; -1; 3; 4])


let[@tail_mod_cons] rec f () = Some (g ())
and[@tail_mod_cons] g () = false && true

let () = assert (f () = Some false)

let[@tail_mod_cons] rec f () = Some (g ())
and[@tail_mod_cons] g () = true || false

let () = assert (f () = Some true)
let () = print_endline "ok"
