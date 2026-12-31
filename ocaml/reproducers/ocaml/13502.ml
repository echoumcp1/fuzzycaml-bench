let glob = ref []

let[@inline never] go () =
  for _ = 0 to 1_000_000 do glob := ref 1 :: !glob done;
  let small = Array.init 10 (fun _ -> ()) in
  Gc.finalise_last (fun () -> print_endline "small") small;
  let large = Array.init 100_000 (fun _ -> ()) in
  Gc.finalise_last (fun () -> print_endline "large") large;
  ignore (Sys.opaque_identity (large, small));
  Gc.full_major ()

let () = go ()
