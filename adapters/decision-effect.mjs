// Pure mapping only. The caller owns trusted mode, native effect and capability.
// No value from the bridge may select mode or prove a native tool identity.
export function createDecisionMapper(isVerifiedNativeRead = () => false) {
  return function mapDecision({ mode, nativeEffect, decision, canHold, nativeTool }) {
    const native = ["allow", "ask", "deny"].includes(nativeEffect) ? nativeEffect : "unknown";
    if (native === "deny") return { action: "native_denial", status: "native", nativeEffect: native };
    if (mode === "OBSERVE") return { action: "pass", status: "observe", nativeEffect: native };
    if (mode !== "PROTECT") return { action: "unavailable", status: "degraded", nativeEffect: native };

    let read = false;
    if (decision === "UNKNOWN" && native !== "unknown") {
      try { read = isVerifiedNativeRead(nativeTool) === true; } catch { read = false; }
    }
    if ((decision === "ALLOW" || read) && native !== "unknown") {
      return { action: "pass", status: read ? "verified_read_no_objection" : "no_lab_objection", nativeEffect: native };
    }
    if (canHold === true) {
      return { action: "hold", status: decision === "DENY" ? "policy_deny" : "unresolved", nativeEffect: native };
    }
    return { action: "unavailable", status: "degraded", nativeEffect: native };
  };
}
