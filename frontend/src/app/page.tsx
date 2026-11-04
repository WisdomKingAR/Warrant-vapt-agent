import { redirect } from "next/navigation";

// Root path redirects to Scope, the first step of a VAPT engagement.
export default function Home() {
  redirect("/scope");
}
