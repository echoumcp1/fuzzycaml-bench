(* From the test of the fix (contexts_1.ml): a guard mutates the scrutinee. *)
type u = { a : bool; mutable b : (bool, int) Either.t }

let[@inline never] f input =
  match input with
  | { a = false; b = _ } -> Result.Error 1
  | { a = _; b = Either.Right _ } -> Result.Error 2
  | { a = _; b = _ } when (input.b <- Either.Right 3; false) -> Result.Error 3
  | { a = true; b = Either.Left y } -> Result.Ok y

let () =
  match f { a = true; b = Either.Left true } with
  | Ok y -> Printf.printf "Ok %d\n" (Obj.magic y : int)
  | Error n -> Printf.printf "Error %d\n" n
  | exception Match_failure _ -> print_endline "Match_failure"
