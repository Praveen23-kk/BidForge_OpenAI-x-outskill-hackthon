"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api-client";
import DashboardNav from "@/components/dashboard/nav";
import { useToast } from "@/components/toast";
import { 
  FileText, 
  ShieldCheck, 
  Layers, 
  ArrowLeft, 
  Plus, 
  Loader2, 
  Calendar,
  Building,
  CheckCircle2,
  ChevronRight,
  Sparkles,
  ClipboardList
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function RFPDetailPage() {
  const params = useParams();
  const router = useRouter();
  const rfpId = params.id as string;
  const { success, error, info } = useToast();

  const [rfp, setRfp] = useState<any>(null);
  const [complianceItems, setComplianceItems] = useState<any[]>([]);
  const [proposals, setProposals] = useState<any[]>([]);
  const [activeTab, setActiveTab] = useState<"structure" | "compliance" | "proposals">("structure");
  
  const [loading, setLoading] = useState(true);
  const [creatingProposal, setCreatingProposal] = useState(false);
  const [proposalTitle, setProposalTitle] = useState("");
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    const loadData = async () => {
      try {
        const [rfpData, compData, propData] = await Promise.all([
          api.rfps.get(rfpId),
          api.compliance.getItems(rfpId),
          api.proposals.list(rfpId),
        ]);
        setRfp(rfpData);
        setComplianceItems(compData);
        setProposals(propData);
      } catch (err) {
        console.error("Failed to load RFP details", err);
        error("Could not fetch RFP details.");
      } finally {
        setLoading(false);
      }
    };
    if (rfpId) loadData();
  }, [rfpId]);

  const handleCreateProposal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!proposalTitle.trim()) return;

    setCreatingProposal(true);
    info(`Initializing proposal draft: "${proposalTitle}"...`);

    try {
      const newProp = await api.proposals.create(rfpId, proposalTitle);
      success("Proposal response workspace created successfully!");
      router.push(`/dashboard/proposals/${newProp.id}`);
    } catch (err: any) {
      error(err.message || "Failed to create proposal response template.");
    } finally {
      setCreatingProposal(false);
    }
  };

  if (loading) {
    /* Shimmer skeleton for RFP detail view */
    return (
      <div className="flex bg-[#000000] min-h-screen text-slate-200 font-sans">
        <DashboardNav />
        <main className="flex-1 p-8 overflow-y-auto max-w-6xl mx-auto flex flex-col justify-start w-full animate-pulse">
          <div className="w-24 h-3 bg-slate-950 rounded mb-4" />
          <div className="w-1/2 h-6 bg-slate-950 rounded mb-3" />
          <div className="w-1/3 h-4 bg-slate-950 rounded mb-8" />
          <div className="flex border-b border-slate-950 mb-6 gap-6 h-10" />
          <div className="bg-[#030509] border border-slate-950 rounded-xl h-64" />
        </main>
      </div>
    );
  }

  if (!rfp) {
    return (
      <div className="flex bg-[#000000] min-h-screen text-slate-200 items-center justify-center">
        <div className="text-center bg-[#030509] border border-slate-900 rounded-2xl p-8 max-w-sm">
          <p className="text-slate-400 text-sm mb-4">RFP document entry not found</p>
          <Link href="/dashboard" className="text-xs bg-white text-black font-bold px-4 py-2 rounded-md hover:bg-slate-100 transition-colors">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="flex bg-[#000000] min-h-screen text-slate-200 font-sans">
      <DashboardNav />

      {/* Main Panel */}
      <main className="flex-1 p-8 overflow-y-auto max-w-6xl mx-auto flex flex-col justify-start w-full">
        
        {/* Header Breadcrumbs */}
        <div className="mb-8">
          <Link 
            href="/dashboard" 
            className="text-[10px] text-slate-500 hover:text-white flex items-center gap-1.5 transition-colors uppercase font-bold tracking-wider mb-4"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Ingestions</span>
          </Link>

          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div className="min-w-0 pr-4">
              <h1 className="text-lg font-bold text-white tracking-tight truncate max-w-xl" title={rfp.title}>
                {rfp.title}
              </h1>
              
              <div className="flex items-center space-x-3.5 mt-2 text-[10px] font-mono text-slate-550">
                {rfp.solicitation_number && (
                  <span className="flex items-center gap-1">
                    <FileText className="w-3 h-3 text-indigo-400" />
                    <span>ID: {rfp.solicitation_number}</span>
                  </span>
                )}
                {rfp.issuing_agency && (
                  <span className="flex items-center gap-1">
                    <Building className="w-3 h-3 text-indigo-400" />
                    <span>Agency: {rfp.issuing_agency}</span>
                  </span>
                )}
                <span className="flex items-center gap-1">
                  <Calendar className="w-3 h-3 text-slate-650" />
                  <span>Uploaded: {new Date(rfp.created_at).toLocaleDateString()}</span>
                </span>
              </div>
            </div>

            <button
              onClick={() => {
                setProposalTitle(`Proposal Response: ${rfp.title.replace(".pdf", "")}`);
                setShowModal(true);
              }}
              className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors flex items-center gap-1.5 shadow-sm shrink-0 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Start Response</span>
            </button>
          </div>
        </div>

        {/* Tab Controls */}
        <div className="flex border-b border-slate-900 mb-6 gap-6 text-xs font-bold tracking-wide uppercase">
          {[
            { id: "structure", label: "Outline Structure" },
            { id: "compliance", label: `Compliance Checklist (${complianceItems.length})` },
            { id: "proposals", label: `Bids & Proposals (${proposals.length})` }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`pb-3.5 transition-colors border-b-2 px-1 relative cursor-pointer ${
                activeTab === tab.id
                  ? "text-indigo-450 border-indigo-500"
                  : "text-slate-500 border-transparent hover:text-slate-200"
              }`}
            >
              {tab.label}
              {activeTab === tab.id && (
                <motion.div 
                  layoutId="activeTabUnderline"
                  className="absolute bottom-0 left-0 right-0 h-[2px] bg-indigo-550"
                  transition={{ type: "spring", stiffness: 380, damping: 30 }}
                />
              )}
            </button>
          ))}
        </div>

        {/* Tab content panels */}
        <div className="flex-1">
          <AnimatePresence mode="wait">
            
            {/* TAB 1: Outlines */}
            {activeTab === "structure" && (
              <motion.div
                key="structure"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="space-y-4"
              >
                {(!rfp.parsed_sections || rfp.parsed_sections.length === 0) ? (
                  <div className="text-center py-12 bg-[#030509] border border-slate-900 rounded-xl max-w-lg mx-auto">
                    <FileText className="w-8 h-8 text-slate-650 mx-auto mb-3" />
                    <h4 className="text-xs font-bold text-white mb-1">No solicitation structure parsed</h4>
                    <p className="text-[10px] text-slate-550 max-w-xs mx-auto">
                      Outline parsing failed or layout contains unstructured data.
                    </p>
                  </div>
                ) : (
                  <div className="bg-[#030509] border border-slate-900 rounded-xl overflow-hidden shadow-sm">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="bg-slate-950/60 border-b border-slate-900 text-slate-500 font-bold uppercase tracking-wider">
                          <th className="p-4 w-1/4">Section Heading</th>
                          <th className="p-4 w-12 text-center">Page</th>
                          <th className="p-4">Extracted Instructions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-900/60 text-slate-350">
                        {rfp.parsed_sections.map((sec: any, idx: number) => (
                          <tr key={idx} className="hover:bg-slate-950/20 transition-colors">
                            <td className="p-4 font-bold text-white align-top">
                              {sec.title}
                            </td>
                            <td className="p-4 text-slate-550 text-center font-mono align-top text-[10px]">
                              {sec.page || "-"}
                            </td>
                            <td className="p-4 text-slate-400 leading-relaxed align-top text-xs max-w-lg">
                              {sec.requirements}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </motion.div>
            )}

            {/* TAB 2: Compliance Checklist */}
            {activeTab === "compliance" && (
              <motion.div
                key="compliance"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="space-y-4"
              >
                {complianceItems.length === 0 ? (
                  <div className="text-center py-12 bg-[#030509] border border-slate-900 rounded-xl max-w-lg mx-auto">
                    <ClipboardList className="w-8 h-8 text-slate-650 mx-auto mb-3" />
                    <h4 className="text-xs font-bold text-white mb-1">No checklist requirements parsed</h4>
                    <p className="text-[10px] text-slate-550 max-w-xs mx-auto">
                      Could not extract specific compliance points from this PDF.
                    </p>
                  </div>
                ) : (
                  <div className="bg-[#030509] border border-slate-900 rounded-xl overflow-hidden shadow-sm">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="bg-slate-950/60 border-b border-slate-900 text-slate-500 font-bold uppercase tracking-wider">
                          <th className="p-4 w-28">Requirement Code</th>
                          <th className="p-4">Condition Description</th>
                          <th className="p-4 w-24">Mandatory</th>
                          <th className="p-4 w-24 text-right">Default State</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-900/60 text-slate-350 font-mono text-[10px]">
                        {complianceItems.map((item: any, idx: number) => (
                          <tr key={idx} className="hover:bg-slate-950/20 transition-colors">
                            <td className="p-4 font-bold text-indigo-400 align-top">
                              {item.requirement_code || `REQ-${idx+1}`}
                            </td>
                            <td className="p-4 font-sans text-xs text-slate-350 leading-relaxed align-top">
                              {item.description}
                            </td>
                            <td className="p-4 align-top">
                              {item.mandatory ? (
                                <span className="text-pink-400 font-bold bg-pink-500/5 border border-pink-500/10 px-1.5 py-0.5 rounded text-[9px] uppercase tracking-wider">Yes</span>
                              ) : (
                                <span className="text-slate-500">No</span>
                              )}
                            </td>
                            <td className="p-4 text-right align-top">
                              <span className="text-[8px] bg-slate-950 border border-slate-900 px-2 py-0.5 rounded text-slate-550 font-sans uppercase font-bold tracking-wider">
                                unresolved
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </motion.div>
            )}

            {/* TAB 3: Proposals */}
            {activeTab === "proposals" && (
              <motion.div
                key="proposals"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="space-y-4"
              >
                {proposals.length === 0 ? (
                  <div className="bg-[#030509] border border-slate-900 rounded-xl p-12 text-center max-w-xl mx-auto shadow-sm relative overflow-hidden">
                    <div className="absolute inset-0 bg-radial-gradient from-indigo-500/5 via-transparent to-transparent opacity-60 pointer-events-none" />
                    
                    <div className="relative z-10 max-w-sm mx-auto">
                      <h3 className="text-xs font-bold text-white mb-2">No response proposals drafted</h3>
                      <p className="text-slate-550 text-[10px] leading-relaxed mb-6">
                        Initialize a response document template. BidForge co-writer uses sections instructions and company reference tools to write drafts.
                      </p>
                      
                      <button
                        onClick={() => {
                          setProposalTitle(`Proposal Response: ${rfp.title.replace(".pdf", "")}`);
                          setShowModal(true);
                        }}
                        className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors cursor-pointer shadow-sm"
                      >
                        Create Proposal Draft
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="grid md:grid-cols-2 gap-6">
                    {proposals.map((prop) => (
                      <div 
                        key={prop.id} 
                        className="bg-[#030509] border border-slate-900 hover:border-slate-800 rounded-xl p-5 flex flex-col justify-between transition-all duration-300 hover:shadow-lg hover:shadow-indigo-500/5 group"
                      >
                        <div>
                          <div className="flex justify-between items-center mb-3">
                            <span className="text-[9px] font-mono text-slate-550">
                              Updated: {new Date(prop.updated_at).toLocaleDateString()}
                            </span>
                            <span className="text-[9px] font-semibold uppercase px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 font-mono">
                              {prop.status}
                            </span>
                          </div>
                          
                          <h4 className="text-xs font-bold text-white mb-1 group-hover:text-indigo-400 transition-colors">{prop.title}</h4>
                        </div>
                        
                        <div className="mt-4 pt-4 border-t border-slate-900/60 flex justify-between items-center">
                          <Link
                            href={`/dashboard/proposals/${prop.id}`}
                            className="text-[11px] font-bold text-indigo-400 hover:text-indigo-300 transition-colors flex items-center gap-0.5"
                          >
                            <span>Open Writer Console</span>
                            <ChevronRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </motion.div>
            )}

          </AnimatePresence>
        </div>

        {/* Create Proposal Modal Popup */}
        <AnimatePresence>
          {showModal && (
            <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-6">
              <motion.div 
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.96 }}
                className="bg-[#030509] border border-slate-900 rounded-2xl w-full max-w-sm p-6 shadow-2xl relative"
              >
                <h3 className="text-sm font-bold text-white mb-1">Initialize Response Proposal</h3>
                <p className="text-slate-550 text-xs mb-5">
                  Provide a title for the generated bid document workspace.
                </p>

                <form onSubmit={handleCreateProposal} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="block text-[9px] font-bold text-slate-500 uppercase tracking-widest">
                      Proposal Title
                    </label>
                    <input
                      type="text"
                      required
                      value={proposalTitle}
                      onChange={(e) => setProposalTitle(e.target.value)}
                      className="w-full bg-black border border-slate-900 rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-700 focus:outline-none focus:border-indigo-500 transition-colors font-semibold"
                    />
                  </div>

                  <div className="flex justify-end space-x-3 mt-6">
                    <button
                      type="button"
                      onClick={() => setShowModal(false)}
                      className="px-3.5 py-2 border border-slate-900 hover:bg-slate-950 rounded-lg text-xs font-bold text-slate-400 transition-colors cursor-pointer"
                    >
                      Cancel
                    </button>
                    
                    <button
                      type="submit"
                      disabled={creatingProposal}
                      className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2 rounded-lg transition-colors flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
                    >
                      {creatingProposal ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          <span>Initializing...</span>
                        </>
                      ) : (
                        <span>Create Proposal</span>
                      )}
                    </button>
                  </div>
                </form>
              </motion.div>
            </div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}
