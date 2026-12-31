let[@inline never] do_something () = print_endline "Hello world"; Ok ()

let[@inline never] f x =
  match do_something () with
  | Ok () -> x
  | Error r -> let _ = !r in x

let () = f ()
