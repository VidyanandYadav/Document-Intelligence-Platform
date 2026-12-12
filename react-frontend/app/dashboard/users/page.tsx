"use client";
import { useState, useEffect } from "react";
import { api, User } from "@/lib/api";
import { Card, CardBody } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { formatDate } from "@/lib/utils";

export default function UsersPage() {
  const [users, setUsers]   = useState<User[]>([]);
  const [me, setMe]         = useState<User | null>(null);

  useEffect(() => {
    api.me().then(u => {
      setMe(u);
      if (u.role === "admin") {
        fetch("http://localhost:8000/api/v1/users", {
          headers: { Authorization: `Bearer ${localStorage.getItem("ekis_token")}` },
        }).then(r => r.json()).then(setUsers);
      }
    });
  }, []);

  if (me?.role !== "admin") {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center">
        <div className="text-5xl mb-4">🔐</div>
        <h2 className="text-xl font-bold text-red-400 mb-2">Access Denied</h2>
        <p className="text-gray-500">Administrator access is required.</p>
      </div>
    );
  }

  const roleBadge: Record<string, "danger" | "warning" | "success"> = {
    admin: "danger", manager: "warning", viewer: "success",
  };

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">User Management</h1>
        <p className="text-gray-500 text-sm mt-1">View and manage all registered accounts</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {[
          { label: "Total Users", value: users.length },
          { label: "Active",      value: users.filter(u => u.is_active).length },
          { label: "Admins",      value: users.filter(u => u.role === "admin").length },
        ].map(({ label, value }) => (
          <div key={label} className="bg-gray-900/60 border border-gray-800 rounded-2xl px-5 py-4">
            <p className="text-xs text-gray-500 font-medium mb-1">{label}</p>
            <p className="text-2xl font-bold text-white">{value}</p>
          </div>
        ))}
      </div>

      <div className="space-y-3">
        {users.map(user => (
          <Card key={user.id}>
            <CardBody className="py-4">
              <div className="flex items-center gap-4">
                <div className="w-11 h-11 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-lg flex-shrink-0">
                  {user.full_name[0].toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <span className="font-semibold text-white text-sm">{user.full_name}</span>
                    <Badge variant={roleBadge[user.role] || "default"}>{user.role}</Badge>
                    {!user.is_active && <Badge variant="default">Inactive</Badge>}
                  </div>
                  <p className="text-xs text-gray-500">{user.email} · Joined {formatDate(user.created_at)}</p>
                </div>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>
    </div>
  );
}
