type 'a rep = Float : float rep | Int : int rep

let[@inline never] g b x =
  let[@local] f : type a. a rep -> a -> float = fun Float a -> a +. 1. in
  if b then f Float (x +. x) else f Int (Sys.opaque_identity 0)

let () = try ignore (g false 0.) with Match_failure _ -> print_endline "Match_failure"
