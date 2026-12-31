module rec A : sig val x : unit -> int val f : int -> int end = struct let x () = 1 let f n = if n = 0 then x () else B.g (n - 1) end
and B : sig val y : unit -> string val g : int -> int end = struct let y () = "b" let g n = if n = 0 then 2 else C.h (n - 1) end
and C : sig val h : int -> int val z : unit -> float end = struct let h n = A.f n let z () = 2.5 end
module M = struct
  module rec P : sig val p : unit -> int end = struct let p () = 10 end
  and Q : sig val q : unit -> string end = struct let q () = "q" end
  let last = Q.q () ^ "!"
end
let () = Printf.printf "%d %s %g %d %d %s %s\n" (A.x ()) (B.y ()) (C.z ()) (A.f 5) (M.P.p ()) (M.Q.q ()) M.last
