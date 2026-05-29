import { useState, useEffect } from "react";
import { api } from "../api";

function Dot({ ok }) {
  return (
    <span className={`inline-block w-2 h-2 rounded-full ${ok ? "bg-green-500" : "bg-red-400"}`} />
  );
}

export default function StatusBar() {
  const [status, setStatus] = useState({ gateway: null });

  useEffect(() => {
    const check = async () => {
      try {
        await api.health();
        setStatus({ gateway: true });
      } catch {
        setStatus({ gateway: false });
      }
    };
    check();
    const id = setInterval(check, 15000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="flex items-center gap-3 text-xs text-gray-500">
      <span className="flex items-center gap-1.5">
        <Dot ok={status.gateway === true} />
        {status.gateway === null ? "Checking..." : status.gateway ? "Services online" : "Services offline"}
      </span>
    </div>
  );
}
