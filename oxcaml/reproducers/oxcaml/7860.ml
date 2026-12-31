(* FLAGS -extension layouts_alpha *)
module F (X : sig
  kind_ k
  type t : k separable
  val arr : unit -> t array
  val len : t array -> int
end) = struct
  let len () = X.len (X.arr ())
end

module Float = F (struct
  kind_ k = value
  type t = float
  let arr () = [| 1.0; 2.0; 3.0 |]
  let len = Array.length
end)

let () = Printf.printf "%d\n" (Float.len ())
