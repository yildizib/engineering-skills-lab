export function exercised(value) {
  if (value) {
    return "yes";
  }
  return "missed branch";
}
export function neverCalled() {
  return "missed function";
}
exercised(true);
