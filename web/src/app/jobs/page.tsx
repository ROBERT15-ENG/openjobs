import { redirect } from "next/navigation";

/** Legacy /jobs listing URL — the homepage is the job board. */
export default function JobsIndexRedirect() {
  redirect("/");
}