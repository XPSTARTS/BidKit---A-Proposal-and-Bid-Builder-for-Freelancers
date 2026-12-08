import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2,
  Mail,
  Pencil,
  Phone,
  Plus,
  Search,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { Client } from "../types/api";

interface ClientFormState {
  name: string;
  email: string;
  company: string;
  phone: string;
  notes: string;
}

const EMPTY_FORM: ClientFormState = {
  name: "",
  email: "",
  company: "",
  phone: "",
  notes: "",
};

export const ClientsPage: React.FC = () => {
  const navigate = useNavigate();
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingClient, setEditingClient] = useState<Client | null>(null);
  const [form, setForm] = useState<ClientFormState>(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fetchClients = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<Client[]>("/clients");
      setClients(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load client records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClients();
  }, []);

  const filteredClients = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return clients;
    return clients.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.email.toLowerCase().includes(q) ||
        (c.company || "").toLowerCase().includes(q)
    );
  }, [clients, search]);

  const openCreateModal = () => {
    setEditingClient(null);
    setForm(EMPTY_FORM);
    setFormError(null);
    setModalOpen(true);
  };

  const openEditModal = (client: Client) => {
    setEditingClient(client);
    setForm({
      name: client.name,
      email: client.email,
      company: client.company || "",
      phone: client.phone || "",
      notes: client.notes || "",
    });
    setFormError(null);
    setModalOpen(true);
  };

  const closeModal = () => {
    if (saving) return;
    setModalOpen(false);
    setEditingClient(null);
    setFormError(null);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim()) {
      setFormError("Full name and email are required.");
      return;
    }

    setSaving(true);
    setFormError(null);
    const payload = {
      name: form.name.trim(),
      email: form.email.trim(),
      company: form.company.trim() || null,
      phone: form.phone.trim() || null,
      notes: form.notes.trim() || null,
    };

    try {
      if (editingClient) {
        const res = await api.patch<Client>(`/clients/${editingClient.id}`, payload);
        setClients((prev) => prev.map((c) => (c.id === editingClient.id ? res.data : c)));
      } else {
        const res = await api.post<Client>("/clients", payload);
        setClients((prev) => [res.data, ...prev]);
      }
      setModalOpen(false);
      setEditingClient(null);
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || "Could not save client record.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (client: Client) => {
    if (!window.confirm(`Delete client "${client.name}"?`)) return;
    try {
      await api.delete(`/clients/${client.id}`);
      setClients((prev) => prev.filter((c) => c.id !== client.id));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to delete client.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Clients</h1>
          <p className="text-xs text-zinc-400 mt-1">
            Manage client contact records isolated strictly to your workspace.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-zinc-950 font-semibold text-xs px-4 py-2.5 transition shrink-0"
        >
          <Plus className="h-4 w-4" />
          <span>Add Client</span>
        </button>
      </div>

      {/* Search Bar */}
      <div className="relative max-w-md">
        <Search className="h-4 w-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by client name, email, or company..."
          className="w-full rounded-xl bg-[#18181B] border border-[#2A2A30] pl-10 pr-4 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none transition"
        />
      </div>

      {error && (
        <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 px-4 py-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="rounded-2xl bg-[#18181B] border border-[#26262B] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#26262B] bg-[#141417] text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                <th className="py-3.5 px-4">Name</th>
                <th className="py-3.5 px-4">Email</th>
                <th className="py-3.5 px-4">Company</th>
                <th className="py-3.5 px-4">Phone</th>
                <th className="py-3.5 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#222227] text-xs">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-zinc-500">
                    Loading client directory...
                  </td>
                </tr>
              ) : filteredClients.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center">
                    <Users className="h-7 w-7 text-zinc-600 mx-auto mb-2" />
                    <div className="text-zinc-300 font-medium">No clients found</div>
                    <p className="text-zinc-500 mt-1">
                      Add your first client to start generating commercial proposals.
                    </p>
                  </td>
                </tr>
              ) : (
                filteredClients.map((client) => (
                  <tr key={client.id} className="hover:bg-[#1E1E22]/70 transition">
                    <td className="py-3.5 px-4 font-semibold text-zinc-100">{client.name}</td>
                    <td className="py-3.5 px-4 text-zinc-300">
                      <span className="inline-flex items-center gap-1.5">
                        <Mail className="h-3.5 w-3.5 text-zinc-500" />
                        {client.email}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-zinc-300">
                      {client.company ? (
                        <span className="inline-flex items-center gap-1.5">
                          <Building2 className="h-3.5 w-3.5 text-zinc-500" />
                          {client.company}
                        </span>
                      ) : (
                        <span className="text-zinc-600">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-zinc-300">
                      {client.phone ? (
                        <span className="inline-flex items-center gap-1.5">
                          <Phone className="h-3.5 w-3.5 text-zinc-500" />
                          {client.phone}
                        </span>
                      ) : (
                        <span className="text-zinc-600">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => navigate(`/?doc_type=proposal&client_id=${client.id}`)}
                          className="rounded-lg bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/30 px-2.5 py-1 text-[11px] font-semibold text-cyan-300 transition"
                        >
                          + Proposal
                        </button>
                        <button
                          type="button"
                          onClick={() => openEditModal(client)}
                          title="Edit client"
                          className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-[#26262C] transition"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(client)}
                          title="Delete client"
                          className="p-1.5 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-[#26262C] transition"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Dark Add / Edit Client Modal */}
      {modalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4"
          onClick={closeModal}
        >
          <div
            className="w-full max-w-lg rounded-2xl bg-[#18181B] border border-[#2C2C33] shadow-2xl p-6 space-y-5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-white">
                  {editingClient ? "Edit Client" : "Add New Client"}
                </h2>
                <p className="text-xs text-zinc-400 mt-0.5">
                  Client details auto-populate in your commercial proposals and PDF exports.
                </p>
              </div>
              <button
                type="button"
                onClick={closeModal}
                className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-[#26262C] transition"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {formError && (
              <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 px-3.5 py-2.5 text-xs text-rose-300">
                {formError}
              </div>
            )}

            <form onSubmit={handleSave} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1.5">
                  Full Name <span className="text-rose-400">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="e.g. Sarah Jenkins"
                  className="w-full rounded-xl bg-[#121215] border border-[#2A2A30] px-3.5 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1.5">
                  Email <span className="text-rose-400">*</span>
                </label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="sarah@company.com"
                  className="w-full rounded-xl bg-[#121215] border border-[#2A2A30] px-3.5 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1.5">Company</label>
                  <input
                    type="text"
                    value={form.company}
                    onChange={(e) => setForm({ ...form, company: e.target.value })}
                    placeholder="Acme Studio"
                    className="w-full rounded-xl bg-[#121215] border border-[#2A2A30] px-3.5 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1.5">Phone</label>
                  <input
                    type="text"
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    placeholder="+1 555 019 2834"
                    className="w-full rounded-xl bg-[#121215] border border-[#2A2A30] px-3.5 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1.5">Notes</label>
                <textarea
                  rows={3}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  placeholder="Preferred billing terms, project goals, or stakeholder notes..."
                  className="w-full rounded-xl bg-[#121215] border border-[#2A2A30] px-3.5 py-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-cyan-500 focus:outline-none resize-none"
                />
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={closeModal}
                  className="rounded-xl bg-[#222227] hover:bg-[#2B2B32] border border-[#32323A] px-4 py-2 text-xs font-medium text-zinc-300 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-zinc-950 transition"
                >
                  {saving ? "Saving..." : editingClient ? "Update Client" : "Save Client"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};