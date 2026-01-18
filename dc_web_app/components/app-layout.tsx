"use client"

import { useState } from "react"
import { TopBar } from "@/components/top-bar"
import { NavigationDrawer } from "@/components/navigation-drawer"

export function AppLayout({ children }: { children: React.ReactNode }) {
  const [drawerOpen, setDrawerOpen] = useState(false)

  return (
    <div className="min-h-screen bg-background">
      <TopBar onMenuClick={() => setDrawerOpen(true)} />
      <NavigationDrawer open={drawerOpen} onOpenChange={setDrawerOpen} />
      <main className="container mx-auto px-6 py-8">
        {children}
      </main>
    </div>
  )
}
