(* FLAGS -extension layouts_beta *)
open Stdlib_stable
type void : void
external void : unit -> void = "%unbox_unit"
let[@inline never] use_void (_ : void) = "void"
type u = #{ v : void; s : string; f : float# }
type t = { mutable u : u }
let () =
  let r = { u = #{ v = void (); s = "a"; f = #1. } } in
  let v = Idx_mut.get r (.u.#v) in
  let w = Idx_mut.get r (.idx_mut((.u)).#v) in
  print_string (Idx_mut.get r (.u.#s) ^ use_void v ^ use_void w)
