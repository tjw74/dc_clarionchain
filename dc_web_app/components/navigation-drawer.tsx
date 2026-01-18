"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { X, TrendingUp, BarChart3 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from "@/components/ui/drawer"
import { cn } from "@/lib/utils"

interface NavigationDrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

const navigationItems = [
  {
    title: "Price Models",
    href: "/price-models",
    icon: TrendingUp,
  },
  {
    title: "MVRV",
    href: "/mvrv",
    icon: BarChart3,
  },
]

export function NavigationDrawer({ open, onOpenChange }: NavigationDrawerProps) {
  const pathname = usePathname()

  return (
    <Drawer open={open} onOpenChange={onOpenChange}>
      <DrawerContent>
        <DrawerHeader>
          <div className="flex items-center justify-between">
            <DrawerTitle>Navigation</DrawerTitle>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onOpenChange(false)}
            >
              <X className="h-5 w-5" />
            </Button>
          </div>
        </DrawerHeader>
        <nav className="flex flex-col gap-2">
          {navigationItems.map((item) => {
            const Icon = item.icon
            const isActive = pathname === item.href
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => onOpenChange(false)}
                className={cn(
                  "flex items-center gap-3 px-4 py-3 rounded-md transition-colors",
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-accent hover:text-accent-foreground"
                )}
              >
                <Icon className="h-5 w-5" />
                <span>{item.title}</span>
              </Link>
            )
          })}
        </nav>
      </DrawerContent>
    </Drawer>
  )
}
