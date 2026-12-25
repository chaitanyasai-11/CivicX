import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Camera, FileText, LogOut, Menu, User, X } from "lucide-react";
import { BRAND_CONFIG } from "../config/branding";
import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "./BrandLogo";

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate("/");
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-medium transition-all duration-200 ${
      isActive
        ? "bg-[#2563EB]/10 text-[#2563EB]"
        : "text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]"
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-[#E2E8F0] bg-white/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-2.5 sm:px-6">
        <Link to="/" aria-label={BRAND_CONFIG.name} className="flex items-center gap-3 shrink-0">
          <span className="md:hidden">
            <BrandLogo size="mobile" />
          </span>
          <span className="hidden md:inline-flex items-center gap-3">
            <BrandLogo size="nav" />
            <span className="border-l border-slate-200 pl-3 text-[11px] font-medium text-slate-500">
              {BRAND_CONFIG.subtitle}
            </span>
          </span>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          <NavLink to="/" end className={navLinkClass}>
            Home
          </NavLink>
          {user ? (
            <>
              <NavLink to="/report" className={navLinkClass}>
                <Camera className="h-4 w-4" />
                Report Problem
              </NavLink>
              <NavLink to="/complaints" className={navLinkClass}>
                <FileText className="h-4 w-4" />
                My Complaints
              </NavLink>
              <NavLink to="/profile" className={navLinkClass}>
                <User className="h-4 w-4" />
                Profile
              </NavLink>
              <button
                type="button"
                onClick={handleLogout}
                className="gov-button ml-2 inline-flex items-center gap-1.5 rounded-xl border border-[#E2E8F0] px-3 py-2 text-sm font-medium text-[#0F172A] hover:bg-[#F8FAFC]"
              >
                <LogOut className="h-4 w-4" />
                Logout
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className={navLinkClass}>
                Login
              </NavLink>
              <Link
                to="/register"
                className="gov-button ml-2 rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8]"
              >
                Get Started
              </Link>
            </>
          )}
        </nav>

        <button
          type="button"
          onClick={() => setMenuOpen((prev) => !prev)}
          className="inline-flex rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden"
          aria-label="Toggle navigation"
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {menuOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            <NavLink to="/" end className={navLinkClass} onClick={() => setMenuOpen(false)}>
              Home
            </NavLink>
            {user ? (
              <>
                <NavLink to="/report" className={navLinkClass} onClick={() => setMenuOpen(false)}>
                  Report Problem
                </NavLink>
                <NavLink to="/complaints" className={navLinkClass} onClick={() => setMenuOpen(false)}>
                  My Complaints
                </NavLink>
                <NavLink to="/profile" className={navLinkClass} onClick={() => setMenuOpen(false)}>
                  Profile
                </NavLink>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-medium text-rose-600 hover:bg-rose-50"
                >
                  <LogOut className="h-4 w-4" />
                  Logout
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login" className={navLinkClass} onClick={() => setMenuOpen(false)}>
                  Login
                </NavLink>
                <NavLink to="/register" className={navLinkClass} onClick={() => setMenuOpen(false)}>
                  Register
                </NavLink>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
