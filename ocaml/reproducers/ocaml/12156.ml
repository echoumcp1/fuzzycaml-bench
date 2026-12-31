module type Empty = sig end

let rec a : int array = let _ = a in [||]
let rec b : float array = let _ = b in [||]
let rec c : (module Empty) = let _ = c in (module struct end)

let () =
  ignore (Sys.opaque_identity c);
  Printf.printf "%d %d\n" (Array.length a) (Array.length b)
