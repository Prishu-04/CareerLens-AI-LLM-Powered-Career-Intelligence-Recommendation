import { Suspense } from "react";
import { WorkspacePage } from "../workspace";
export const dynamic = "force-dynamic";
export default function RoutedPage() { return <Suspense fallback={<main id="main" className="page-wrap"><div className="skeleton"/></main>}><WorkspacePage/></Suspense>; }
