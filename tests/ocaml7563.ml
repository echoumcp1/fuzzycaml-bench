module A = struct let x = 42 let name = "module" end
module B = struct
  module E = A
  exception E of int
end
module C = struct
  type t = ..
  module K = A
  type t += K | L
end
let[@inline never] f g = try g (); "none" with B.E n -> "E" ^ string_of_int n | _ -> "other"
let () =
  print_endline (f (fun () -> raise (B.E 3)));
  print_endline (Printexc.to_string (B.E 4));
  print_endline (match Sys.opaque_identity C.K with C.K -> "K" | C.L -> "L" | _ -> "?")
