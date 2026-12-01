"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { api, type Citation } from "@/lib/api-client";
import DashboardNav from "@/components/dashboard/nav";
import { useToast } from "@/components/toast";
import { 
  ArrowLeft, 
  FileDown, 
  Save, 
  Loader2, 
  AlertTriangle, 
  CheckCircle2, 
  FileText, 
  ShieldAlert, 
  ArrowRight,
  RefreshCw,
  PlusCircle,
  Sparkles,
  Check,
  Activity,
  Info,
  BookOpen
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function ProposalWorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const proposalId = params.id as string;
  const { success, error, info } = useToast();

  const [proposal, setProposal] = useState<any>(null);
  const [rfp, setRfp] = useState<any>(null);
  
  // RFP Requirements (Left Column)
  const [requirements, setRequirements] = useState<any[]>([]);
  const [selectedRequirement, setSelectedRequirement] = useState<any>(null);

  // Compliance Alerts (Right Column)
  const [complianceScore, setComplianceScore] = useState<number>(100);
  const [missingItems, setMissingItems] = useState<string[]>([]);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [recommendations, setRecommendations] = useState<string[]>([]);

  // Detailed stats for charts
  const [mandatoryMet, setMandatoryMet] = useState(0);
  const [mandatoryTotal, setMandatoryTotal] = useState(0);
  const [optionalMet, setOptionalMet] = useState(0);
  const [optionalTotal, setOptionalTotal] = useState(0);

  // Proposal Editor (Center Column)
  const [draftContent, setDraftContent] = useState<string>("");
  const [activeSectionId, setActiveSectionId] = useState<string>("sec_1");
  const [additionalContext, setAdditionalContext] = useState<string>("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [auditing, setAuditing] = useState(false);
  const [exporting, setExporting] = useState(false);
  
  // Active audit scanner steps
  const [auditStep, setAuditStep] = useState(0);
  const [auditStepsLog, setAuditStepsLog] = useState<string[]>([]);

  const loadData = async () => {
    try {
      const propData = await api.proposals.get(proposalId);
      setProposal(propData);

      const rfpData = await api.rfps.get(propData.rfp_id);
      setRfp(rfpData);

      // Load RFP compliance/requirement items
      const compData = await api.compliance.getItems(propData.rfp_id);
      setRequirements(compData);
      
      // Load current active section draft content
      if (rfpData.parsed_sections && rfpData.parsed_sections.length > 0) {
        const firstSec = rfpData.parsed_sections[0];
        setActiveSectionId(firstSec.id);
        setDraftContent(propData.draft_content?.[firstSec.id] || "");
      }

      // Initial compliance calculation
      calculateStats(compData, propData.draft_content || {});
    } catch (err) {
      console.error("Failed to load workspace data", err);
      error("Failed to fetch proposal workspace assets.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (proposalId) loadData();
  }, [proposalId]);

  // Evaluates statistics and metrics for custom charts and circular score gauge
  const calculateStats = (reqList: any[], drafts: any) => {
    const fullText = Object.values(drafts).join("\n").toLowerCase();
    
    const missing: string[] = [];
    const warnList: string[] = [];
    const recs: string[] = [];
    
    let mandTotalCount = 0;
    let mandMetCount = 0;
    let optTotalCount = 0;
    let optMetCount = 0;

    reqList.forEach((req, idx) => {
      // Basic keyword checker simulation
      const keywords = req.description.toLowerCase().split(" ").slice(0, 3);
      const isMet = keywords.every((kw: string) => kw.length < 3 || fullText.includes(kw));
      
      if (req.mandatory) {
        mandTotalCount++;
        if (isMet) mandMetCount++;
      } else {
        optTotalCount++;
        if (isMet) optMetCount++;
      }

      if (!isMet) {
        if (req.mandatory) {
          missing.push(req.description);
          recs.push(`Address mandatory requirement: "${req.description.substring(0, 50)}..."`);
        } else {
          warnList.push(`Optional requirement not addressed: "${req.description.substring(0, 50)}..."`);
        }
      }
    });

    const totalMet = reqList.length - missing.length;
    const score = reqList.length > 0 ? Math.round((totalMet / reqList.length) * 100) : 100;
    
    setComplianceScore(score);
    setMissingItems(missing);
    setWarnings(warnList);
    setRecommendations(recs);

    setMandatoryMet(mandMetCount);
    setMandatoryTotal(mandTotalCount);
    setOptionalMet(optMetCount);
    setOptionalTotal(optTotalCount);
  };

  const activeCitations: Citation[] = proposal?.citations?.[activeSectionId] || [];

  const handleSaveDraft = async () => {
    if (!proposal || !activeSectionId) return;
    setSaving(true);
    
    try {
      const updatedDraft = { ...proposal.draft_content, [activeSectionId]: draftContent };
      const updatedProp = await api.proposals.update(proposalId, {
        draft_content: updatedDraft
      });
      setProposal(updatedProp);
      success("Section draft saved successfully.");
      calculateStats(requirements, updatedProp.draft_content || {});
    } catch (err: any) {
      error(`Error saving draft: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleGenerateSection = async () => {
    if (!proposal || !activeSectionId) return;
    setGenerating(true);
    info("Retrieving knowledge base sources and writing the section draft...");

    // Find active section details from RFP parsed sections
    const activeSec = rfp.parsed_sections?.find((s: any) => s.id === activeSectionId);
    const sectionId = activeSectionId;
    const previousDraft = draftContent;

    try {
      setDraftContent("");
      const finalText = await api.proposals.generateSectionStream(
        proposalId,
        {
          sectionId,
          sectionTitle: activeSec?.title || "Proposal Section",
          requirements: activeSec?.requirements || "Write response.",
          additionalContext,
        },
        {
          // Sources arrive before the text, so they are visible while the draft is written
          onSources: (citations) =>
            setProposal((prev: any) => ({
              ...prev,
              citations: { ...(prev?.citations || {}), [sectionId]: citations },
            })),
          onToken: (text) => setDraftContent((prev) => prev + text),
        }
      );

      const updatedDrafts = { ...(proposal.draft_content || {}), [sectionId]: finalText };
      setProposal((prev: any) => ({ ...prev, draft_content: updatedDrafts }));
      setDraftContent(finalText);
      success("Draft written from your knowledge base. Sources are listed under the editor.");
      calculateStats(requirements, updatedDrafts);
    } catch (err: any) {
      setDraftContent(previousDraft);
      error(`Generation failed: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleAuditCheck = async () => {
    if (!proposal) return;
    setAuditing(true);
    setAuditStep(1);
    setAuditStepsLog(["Scanning drafted markdown proposal segments..."]);
    info("Running deep AI compliance checklist audit...");

    // Simulated scanning steps progression
    setTimeout(() => {
      setAuditStep(2);
      setAuditStepsLog(prev => [...prev, "Comparing drafts against mandatory RFP rules..."]);
    }, 1200);

    setTimeout(() => {
      setAuditStep(3);
      setAuditStepsLog(prev => [...prev, "Querying ChromaDB vector reference indexes..."]);
    }, 2400);

    try {
      // Trigger actual AI compliance checks
      const updatedCompItems = await api.compliance.verify(proposalId);
      
      setTimeout(() => {
        // Extract alerts from backend output
        const missing: string[] = [];
        const warnList: string[] = [];
        const recs: string[] = [];
        
        let mandTotalCount = 0;
        let mandMetCount = 0;
        let optTotalCount = 0;
        let optMetCount = 0;

        updatedCompItems.forEach((item: any) => {
          const isMandatory = item.mandatory !== false;
          if (isMandatory) {
            mandTotalCount++;
            if (item.status === "met") mandMetCount++;
          } else {
            optTotalCount++;
            if (item.status === "met") optMetCount++;
          }

          if (item.status === "failed") {
            missing.push(item.description);
            if (item.remediation_suggestion) {
              recs.push(item.remediation_suggestion);
            }
          } else if (item.status === "partial" || item.status === "unresolved") {
            warnList.push(item.description);
            if (item.remediation_suggestion) {
              recs.push(item.remediation_suggestion);
            }
          }
        });

        const totalMet = updatedCompItems.filter((i: any) => i.status === "met").length;
        const score = updatedCompItems.length > 0 ? Math.round((totalMet / updatedCompItems.length) * 100) : 100;
        
        setComplianceScore(score);
        setMissingItems(missing);
        setWarnings(warnList);
        setRecommendations(recs);
        
        setMandatoryMet(mandMetCount);
        setMandatoryTotal(mandTotalCount || requirements.filter(r => r.mandatory).length);
        setOptionalMet(optMetCount);
        setOptionalTotal(optTotalCount || requirements.filter(r => !r.mandatory).length);

        setAuditing(false);
        setAuditStep(0);
        setAuditStepsLog([]);
        success("AI compliance audit finished! Checklist items updated.");
      }, 3600);

    } catch (err: any) {
      error(`Audit check failed: ${err.message}`);
      setAuditing(false);
      setAuditStep(0);
      setAuditStepsLog([]);
    }
  };

  const handleExport = async (format: "docx" | "pdf") => {
    if (!proposal) return;
    setExporting(true);
    info(`Compiling layout chapters into ${format.toUpperCase()} format...`);

    try {
      const blob = await api.proposals.downloadExport(proposalId, format);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      const ext = format === "docx" ? "docx" : "pdf";
      link.download = `${proposal.title.replace(/\s+/g, "_")}_response.${ext}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      success(`${format.toUpperCase()} document downloaded successfully.`);
    } catch (err: any) {
      error(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex bg-[#000000] min-h-screen text-slate-200 font-sans">
        <DashboardNav />
        <div className="flex-1 flex flex-col h-full items-center justify-center">
          <Loader2 className="w-6 h-6 text-indigo-500 animate-spin mb-2" />
          <span className="text-xs text-slate-500 font-mono">Loading proposal workspace...</span>
        </div>
      </div>
    );
  }

  // Circular gauge config
  const radius = 28;
  const strokeWidth = 5;
  const normalizedRadius = radius - strokeWidth;
  const circumference = normalizedRadius * 2 * Math.PI;
  const strokeDashoffset = circumference - (complianceScore / 100) * circumference;

  let gaugeColor = "#ef4444"; // red
  let glowColor = "shadow-red-500/10";
  if (complianceScore >= 80) {
    gaugeColor = "#10b981"; // emerald
    glowColor = "shadow-emerald-500/10";
  } else if (complianceScore >= 50) {
    gaugeColor = "#f59e0b"; // amber
    glowColor = "shadow-amber-500/10";
  }

  return (
    <div className="flex bg-[#000000] h-screen text-slate-200 overflow-hidden font-sans">
      <DashboardNav />

      {/* Main Workspace Frame */}
      <div className="flex-1 flex flex-col h-full overflow-hidden w-full">
        
        {/* Top Header Panel */}
        <header className="h-16 border-b border-slate-900 px-6 flex items-center justify-between shrink-0 bg-black/60 backdrop-blur-md relative z-10">
          <div className="min-w-0 pr-4">
            <Link 
              href={`/dashboard/rfps/${rfp?.id}`} 
              className="text-[9px] text-slate-500 hover:text-white transition-colors flex items-center gap-1 uppercase font-bold tracking-wider mb-0.5"
            >
              <ArrowLeft className="w-3 h-3" />
              <span>Back to Solicitation outline</span>
            </Link>
            <h1 className="text-xs font-bold text-white truncate max-w-md">{proposal?.title}</h1>
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={handleAuditCheck}
              disabled={auditing}
              className="bg-black border border-slate-900 hover:border-slate-800 text-slate-350 text-xs font-semibold px-3.5 py-2 rounded-lg transition-all flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
            >
              {auditing ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <RefreshCw className="w-3.5 h-3.5 text-indigo-400" />
              )}
              <span>Run AI Audit</span>
            </button>
            
            <button
              onClick={() => handleExport("docx")}
              disabled={exporting}
              className="bg-black border border-slate-900 hover:border-slate-800 text-slate-350 text-xs font-semibold px-3.5 py-2 rounded-lg transition-all flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
            >
              {exporting ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <FileDown className="w-3.5 h-3.5 text-indigo-400" />
              )}
              <span>Download DOCX</span>
            </button>

            <button
              onClick={() => handleExport("pdf")}
              disabled={exporting}
              className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-3.5 py-2 rounded-lg transition-all flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
            >
              {exporting ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin text-black" />
              ) : (
                <FileDown className="w-3.5 h-3.5 text-black" />
              )}
              <span>Download PDF</span>
            </button>
          </div>
        </header>

        {/* Content Workspace Split: RFP Requirements (Left) | Editor (Center) | Compliance Alerts (Right) */}
        <div className="flex-1 flex overflow-hidden w-full relative">
          
          {/* Auditing holographic overlay */}
          <AnimatePresence>
            {auditing && (
              <motion.div 
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="absolute inset-0 bg-black/85 z-40 flex flex-col items-center justify-center p-8 backdrop-blur-sm"
              >
                <div className="max-w-md w-full bg-[#030509] border border-indigo-500/20 p-8 rounded-2xl space-y-6 shadow-2xl relative overflow-hidden">
                  <div className="absolute top-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-indigo-500 to-transparent animate-pulse" />
                  
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-indigo-500/10 border border-indigo-500/30 rounded-xl flex items-center justify-center text-indigo-400 shrink-0 animate-pulse">
                      <Activity className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-white">AI Compliance Scanning...</h3>
                      <p className="text-[10px] text-slate-500 font-mono">Running deep semantic audit verification</p>
                    </div>
                  </div>

                  {/* Laser line simulator inside progress */}
                  <div className="space-y-3 font-mono text-[10px] text-slate-400 bg-black/45 border border-slate-950 p-4 rounded-xl leading-relaxed min-h-[100px] flex flex-col justify-start">
                    {auditStepsLog.map((log, idx) => (
                      <div key={idx} className="flex items-center gap-2 text-indigo-450">
                        <Check className="w-3 h-3 text-emerald-400 shrink-0" />
                        <span>{log}</span>
                      </div>
                    ))}
                    <div className="flex items-center gap-2 italic text-slate-550 mt-1 animate-pulse">
                      <Loader2 className="w-3 h-3 animate-spin text-indigo-400 shrink-0" />
                      <span>Checking keywords and matching parameters...</span>
                    </div>
                  </div>

                  <div className="h-1 bg-slate-950 rounded-full overflow-hidden border border-slate-900">
                    <motion.div 
                      className="h-full bg-gradient-to-r from-indigo-500 to-fuchsia-500 rounded-full"
                      initial={{ width: "0%" }}
                      animate={{ width: `${auditStep * 33}%` }}
                      transition={{ duration: 1 }}
                    />
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* LEFT COLUMN: RFP Requirements */}
          <aside className="w-72 border-r border-slate-900 bg-[#030509]/30 flex flex-col overflow-hidden shrink-0">
            <div className="p-4 border-b border-slate-900 bg-slate-950/20">
              <h3 className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">RFP Requirements</h3>
              <p className="text-[9px] text-slate-650 mt-0.5">Parsed compliance rules list</p>
            </div>
            
            <div className="flex-1 overflow-y-auto p-3 space-y-2">
              {requirements.length === 0 ? (
                <p className="text-xs text-slate-650 text-center py-6">No requirements parsed.</p>
              ) : (
                requirements.map((req, idx) => {
                  const isSelected = selectedRequirement?.id === req.id;
                  return (
                    <div
                      key={req.id}
                      onClick={() => setSelectedRequirement(req)}
                      className={`p-3 rounded-lg border text-left cursor-pointer transition-all ${
                        isSelected
                          ? "bg-slate-950 border-indigo-500/60 shadow-sm"
                          : "bg-black border-slate-900/60 hover:border-slate-800/80"
                      }`}
                    >
                      <div className="flex justify-between items-center mb-1.5">
                        <span className="font-mono text-[9px] font-bold text-indigo-450">
                          {req.requirement_code || `REQ-${idx+1}`}
                        </span>
                        <span className={`text-[8px] font-bold uppercase px-1 rounded ${
                          req.mandatory ? "text-pink-400 bg-pink-500/5 border border-pink-500/10" : "text-slate-550 bg-slate-950"
                        }`}>
                          {req.mandatory ? "Mandatory" : "Optional"}
                        </span>
                      </div>
                      <p className="text-[10.5px] text-slate-350 line-clamp-3 leading-relaxed">
                        {req.description}
                      </p>
                    </div>
                  );
                })
              )}
            </div>
          </aside>

          {/* CENTER COLUMN: Proposal Editor */}
          <main className="flex-1 p-6 flex flex-col overflow-y-auto min-w-0 bg-[#030509]/10 relative">
            <div className="flex-1 flex flex-col gap-5">
              
              {/* Active Section selector */}
              <div className="flex items-center gap-3">
                <select
                  value={activeSectionId}
                  onChange={(e) => {
                    const secId = e.target.value;
                    setActiveSectionId(secId);
                    setDraftContent(proposal?.draft_content?.[secId] || "");
                  }}
                  disabled={generating}
                  className="bg-black border border-slate-900 rounded-lg px-3 py-2.5 text-xs font-bold text-white focus:outline-none focus:border-indigo-500"
                >
                  {rfp?.parsed_sections?.map((sec: any) => (
                    <option key={sec.id} value={sec.id}>
                      {sec.title}
                    </option>
                  ))}
                </select>
                <span className="text-slate-700 text-xs font-mono">/ draft workspace</span>
              </div>

              {/* Text Area */}
              <div className="flex-1 flex flex-col space-y-2 relative">
                <div className="flex justify-between items-center">
                  <label className="text-[9px] font-bold text-slate-550 uppercase tracking-widest">
                    Response Text Editor (Supports Markdown format)
                  </label>
                  
                  <button
                    onClick={handleSaveDraft}
                    disabled={saving}
                    className="bg-slate-950 border border-slate-900 hover:border-slate-850 text-slate-350 text-[10px] font-bold px-3 py-1.5 rounded-md transition-colors flex items-center gap-1 cursor-pointer"
                  >
                    {saving ? (
                      <Loader2 className="w-3 h-3 animate-spin" />
                    ) : (
                      <Save className="w-3 h-3 text-indigo-400" />
                    )}
                    <span>Save Draft</span>
                  </button>
                </div>

                <div className="flex-1 min-h-[300px] relative rounded-xl border border-slate-900 bg-black overflow-hidden focus-within:border-indigo-500 transition-colors">
                  {/* Glowing holographic scanner line when auditing */}
                  {auditing && (
                    <motion.div 
                      className="absolute left-0 right-0 h-0.5 bg-indigo-500/50 shadow-[0_0_12px_#6366f1] z-10"
                      animate={{ y: [0, 400, 0] }}
                      transition={{ repeat: Infinity, duration: 2.2, ease: "easeInOut" }}
                    />
                  )}
                  
                  <textarea
                    value={draftContent}
                    onChange={(e) => setDraftContent(e.target.value)}
                    placeholder="Co-write response sections... You can prompt Mistral RAG context models below to draft text based on uploaded certifications and proposals."
                    className="w-full h-full min-h-[300px] bg-transparent border-0 p-4 text-xs font-mono leading-relaxed text-slate-350 placeholder-slate-700 focus:outline-none focus:ring-0 resize-none"
                  />
                </div>
              </div>

              {/* Sources the active section was written from */}
              {activeCitations.length > 0 && (
                <div className="bg-[#030509] border border-slate-900 p-5 rounded-xl space-y-3 shadow-sm">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-1.5">
                      <BookOpen className="w-4 h-4 text-indigo-400" />
                      <span>Sources ({activeCitations.length})</span>
                    </h4>
                    <p className="text-[10px] text-slate-500 mt-0.5 leading-relaxed">
                      Knowledge base passages this draft was written from. Numbers match the [n] markers in the text.
                    </p>
                  </div>
                  <ol className="space-y-2">
                    {activeCitations.map((citation) => (
                      <li
                        key={citation.chunk_id || citation.index}
                        className="flex gap-3 bg-black/45 border border-slate-900/60 rounded-lg p-3"
                      >
                        <span className="text-[10px] font-mono font-bold text-indigo-300 shrink-0">[{citation.index}]</span>
                        <div className="min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-[11px] font-bold text-white break-all">{citation.title}</span>
                            {citation.category && (
                              <span className="text-[9px] font-mono uppercase tracking-wide text-slate-400 border border-slate-800 rounded px-1.5 py-0.5">
                                {citation.category.replace(/_/g, " ")}
                              </span>
                            )}
                          </div>
                          <p className="text-[10px] text-slate-400 leading-relaxed">{citation.snippet}</p>
                        </div>
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {/* RAG prompts */}
              <div className="bg-[#030509] border border-slate-900 p-5 rounded-xl space-y-4 shadow-sm">
                <div>
                  <h4 className="text-xs font-bold text-white flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-indigo-400" />
                    <span>RAG Generator Console</span>
                  </h4>
                  <p className="text-[10px] text-slate-550 mt-0.5 leading-relaxed">
                    Uses Mistral to write response drafts matching RFP instructions and your uploaded library files.
                  </p>
                </div>

                <div>
                  <input
                    type="text"
                    value={additionalContext}
                    onChange={(e) => setAdditionalContext(e.target.value)}
                    placeholder="e.g. 'Inject credentials from past cloud projects and emphasize security audits compliance'"
                    className="w-full bg-black border border-slate-900 rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-755 focus:outline-none focus:border-indigo-500 transition-colors font-semibold"
                  />
                </div>

                <button
                  onClick={handleGenerateSection}
                  disabled={generating}
                  className="w-full bg-gradient-to-r from-indigo-650 to-purple-650 hover:from-indigo-550 hover:to-purple-550 text-white font-bold py-2.5 rounded-lg text-xs transition-all flex items-center justify-center space-x-2 disabled:opacity-50 cursor-pointer border border-indigo-500/20 shadow-md shadow-indigo-500/5"
                >
                  {generating ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Writing response section...</span>
                    </>
                  ) : (
                    <span>Generate Response Draft (RAG)</span>
                  )}
                </button>
              </div>

            </div>
          </main>

          {/* RIGHT COLUMN: Compliance Alerts */}
          <aside className="w-80 border-l border-slate-900 bg-[#030509]/30 flex flex-col overflow-y-auto shrink-0">
            <div className="p-4 border-b border-slate-900 bg-slate-950/20 flex justify-between items-center gap-3">
              <div>
                <h3 className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Compliance Status</h3>
                <p className="text-[9px] text-slate-650 mt-0.5">Real-time validation alerts</p>
              </div>

              {/* SVG radial compliance score gauge */}
              <div className="relative flex items-center justify-center w-14 h-14 shrink-0">
                <svg height={radius * 2} width={radius * 2} className="transform -rotate-90">
                  <circle
                    stroke="#0a0f1d"
                    fill="transparent"
                    strokeWidth={strokeWidth}
                    r={normalizedRadius}
                    cx={radius}
                    cy={radius}
                  />
                  <motion.circle
                    stroke={gaugeColor}
                    fill="transparent"
                    strokeWidth={strokeWidth}
                    strokeDasharray={circumference + ' ' + circumference}
                    strokeDashoffset={strokeDashoffset}
                    r={normalizedRadius}
                    cx={radius}
                    cy={radius}
                    strokeLinecap="round"
                    className="transition-all duration-500"
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-[10px] font-mono font-bold text-white">{complianceScore}%</span>
                  <span className="text-[6px] text-slate-550 font-bold uppercase tracking-wide">Score</span>
                </div>
              </div>
            </div>

            <div className="p-4 space-y-5">
              
              {/* Compliance visual breakdown charts */}
              <div className="bg-black/45 border border-slate-900/60 p-3.5 rounded-xl space-y-3">
                <h4 className="text-[8.5px] font-bold text-slate-500 uppercase tracking-wider font-mono">Checklist metrics</h4>
                
                {/* Mandatory items bar chart */}
                <div className="space-y-1">
                  <div className="flex justify-between text-[9px] font-mono text-slate-400">
                    <span>Mandatory Items Met</span>
                    <span>{mandatoryMet}/{mandatoryTotal}</span>
                  </div>
                  <div className="h-1.5 bg-slate-950 rounded-full overflow-hidden border border-slate-900">
                    <div 
                      className="h-full bg-emerald-500 rounded-full transition-all duration-500" 
                      style={{ width: `${mandatoryTotal > 0 ? (mandatoryMet / mandatoryTotal) * 100 : 100}%` }}
                    />
                  </div>
                </div>

                {/* Optional items bar chart */}
                <div className="space-y-1">
                  <div className="flex justify-between text-[9px] font-mono text-slate-400">
                    <span>Optional Checklist Met</span>
                    <span>{optionalMet}/{optionalTotal}</span>
                  </div>
                  <div className="h-1.5 bg-slate-950 rounded-full overflow-hidden border border-slate-900">
                    <div 
                      className="h-full bg-indigo-400 rounded-full transition-all duration-500" 
                      style={{ width: `${optionalTotal > 0 ? (optionalMet / optionalTotal) * 100 : 100}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* Alert items: Missing items */}
              {missingItems.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-[9px] font-bold text-red-450 uppercase tracking-wider flex items-center gap-1.5">
                    <ShieldAlert className="w-3.5 h-3.5 text-red-400" />
                    <span>Missing Mandatory Items ({missingItems.length})</span>
                  </h4>
                  <div className="space-y-1.5">
                    {missingItems.map((item, idx) => (
                      <div key={idx} className="bg-red-500/5 border border-red-500/10 text-red-300 text-[10px] leading-relaxed p-2.5 rounded-lg">
                        {item}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Alert items: Warnings */}
              {warnings.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-slate-900/60">
                  <h4 className="text-[9px] font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>Warnings / Gaps ({warnings.length})</span>
                  </h4>
                  <div className="space-y-1.5">
                    {warnings.map((item, idx) => (
                      <div key={idx} className="bg-amber-500/5 border border-amber-500/10 text-amber-300 text-[10px] leading-relaxed p-2.5 rounded-lg">
                        {item}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Alert items: Recommendations */}
              {recommendations.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-slate-900/60">
                  <h4 className="text-[9px] font-bold text-indigo-400 uppercase tracking-wider flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Remediation Plan ({recommendations.length})</span>
                  </h4>
                  <div className="space-y-1.5">
                    {recommendations.map((item, idx) => (
                      <div key={idx} className="bg-indigo-500/5 border border-indigo-500/10 text-indigo-300 text-[10px] leading-relaxed p-2.5 rounded-lg">
                        {item}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {missingItems.length === 0 && warnings.length === 0 && (
                <div className="text-center py-10">
                  <CheckCircle2 className="w-8 h-8 text-emerald-450 mx-auto mb-2 animate-bounce" />
                  <p className="text-xs text-slate-350 font-bold">100% Fully Compliant</p>
                  <p className="text-[10px] text-slate-550 mt-1 max-w-[185px] mx-auto leading-relaxed">
                    No missing requirements or warning flags detected. Ready for export!
                  </p>
                </div>
              )}

            </div>
          </aside>

        </div>

      </div>
    </div>
  );
}
