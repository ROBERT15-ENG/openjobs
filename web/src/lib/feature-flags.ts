export function enableInAppApply(): boolean {
  return process.env.NEXT_PUBLIC_ENABLE_IN_APP_APPLY === "true";
}