import { Suspense } from "react";
import { WorkspacePage } from "./workspace";
export default function HomePage() { return <Suspense fallback={<main id="main" className="page-wrap"><div className="skeleton"/></main>}><WorkspacePage forcedPath="/"/></Suspense>; }
