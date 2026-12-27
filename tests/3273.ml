external box_f : float# -> float = "%box_float"
external unbox_f : float -> float# = "%unbox_float"
let[@inline never] f ~(a : int) ~(b : float#) ~(c : string) : float# = unbox_f (float a +. box_f b +. float (String.length c))
let[@inline never] g (f : a:int -> b:float# -> c:string -> float#) = f ~b:#2.5
let () =
  let h = g f in
  let k = f ~c:"abc" in
  Printf.printf "%g\n" (box_f (h ~a:1 ~c:"xy"));
  Printf.printf "%g\n" (box_f (k ~a:1 ~b:#0.5))
