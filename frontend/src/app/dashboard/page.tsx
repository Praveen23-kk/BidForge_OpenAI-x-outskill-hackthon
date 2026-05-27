"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { api } from "@/lib/api-client";
import DashboardNav from "@/components/dashboard/nav";
import { useToast } from "@/components/toast";
import { 
  UploadCloud, 
  FileText, 
  Trash2, 
  Loader2, 
  CheckCircle2, 
  AlertCircle, 
  ArrowUpRight, 
  Sparkles,
  Database,
  Plus
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function DashboardPage() {
  const [rfps, setRfps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  
  // Ingestion upload/parsing states
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStep, setUploadStep] = useState<string>("");
  const [activeFileName, setActiveFileName] = useState("");
  
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { success, error, info } = useToast();

  const fetchRFPs = async () => {
    try {
      const data = await api.rfps.list();
      setRfps(data);
    } catch (err) {
      console.error("Failed to fetch RFPs", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRFPs();
  }, []);

  // Poll for status updates if any RFP is currently in 'parsing' state
  useEffect(() => {
    const hasParsing = rfps.some(rfp => rfp.status === "parsing");
    if (!hasParsing) return;

    const interval = setInterval(() => {
      fetchRFPs();
    }, 4000);

    return () => clearInterval(interval);
  }, [rfps]);

  // Handle visual upload simulation helper
  useEffect(() => {
    if (!uploading) return;
    
    // Simulate steps based on time
    const timer = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev < 40) {
          setUploadStep("Uploading RFP document (25%)...");
          return prev + 5;
        } else if (prev < 70) {
          setUploadStep("Extracting PDF layout text (55%)...");
          return prev + 3;
        } else if (prev < 95) {
          setUploadStep("AI outline structuring & compliance checklist (85%)...");
          return prev + 1;
        }
        return prev;
      });
    }, 400);

    return () => clearInterval(timer);
  }, [uploading]);

  const processFile = async (file: File) => {
    if (!file.name.endsWith(".pdf")) {
      error("Only PDF documents are supported.");
      return;
    }

    setUploading(true);
    setUploadProgress(10);
    setUploadStep("Starting ingestion pipeline...");
    setActiveFileName(file.name);
    info(`Uploading "${file.name}" to ingestion engine...`);

    try {
      const result = await api.rfps.upload(file);
      
      // Keep simulating progress while backend processes
      setUploadProgress(70);
      setUploadStep("Structuring sections & parsing requirements...");
      
      // Wait a moment for background worker
      setTimeout(async () => {
        await fetchRFPs();
        setUploadProgress(100);
        setUploadStep("Completed!");
        success(`Successfully ingested and outline-analyzed: ${file.name}`);
        
        setTimeout(() => {
          setUploading(false);
          setUploadProgress(0);
          setUploadStep("");
          setActiveFileName("");
        }, 1000);
      }, 3000);

    } catch (err: any) {
      error(err.message || "Failed to upload document.");
      setUploading(false);
      setUploadProgress(0);
      setUploadStep("");
      setActiveFileName("");
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    processFile(file);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  const handleSeedDemo = async () => {
    info("Seeding Smart City transit RFP demo dataset...");
    try {
      await api.rfps.seed();
      await fetchRFPs();
      success("Smart City Municipal Transit RFP seeded successfully! Feel free to open workspace.");
    } catch (err: any) {
      error(err.message || "Failed to seed demo RFP.");
    }
  };

  const handleDeleteRFP = async (id: string, e: React.MouseEvent, title: string) => {
    e.preventDefault();
    if (!confirm(`Are you sure you want to delete "${title}" and all its proposals?`)) return;

    try {
      await api.rfps.delete(id);
      setRfps(rfps.filter((rfp) => rfp.id !== id));
      success(`Solicitation "${title}" deleted.`);
    } catch (err) {
      error("Failed to delete RFP.");
    }
  };

  return (
    <div 
      className="flex bg-[#000000] min-h-screen text-slate-200 font-sans"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <DashboardNav />

      {/* Drag & Drop Visual Overlay Overlay */}
      <AnimatePresence>
        {isDragging && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-6 border-4 border-dashed border-indigo-500/50 m-4 rounded-3xl"
          >
            <div className="text-center space-y-4 pointer-events-none">
              <div className="w-20 h-20 bg-indigo-500/10 border border-indigo-500/30 rounded-2xl flex items-center justify-center mx-auto animate-bounce">
                <UploadCloud className="w-10 h-10 text-indigo-400" />
              </div>
              <h2 className="text-lg font-bold text-white">Drop your RFP PDF file here</h2>
              <p className="text-xs text-slate-400 max-w-xs mx-auto">
                BidForge will extract layout hierarchies and checklist compliance parameters.
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Workspace Panel */}
      <main className="flex-1 p-8 overflow-y-auto max-w-6xl mx-auto flex flex-col justify-start w-full">
        
        {/* Header Title */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-8">
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
              RFP Ingest Workspace
            </h1>
            <p className="text-xs text-slate-500 mt-1">Upload and auto-outline bid solicitations</p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleSeedDemo}
              className="bg-black hover:bg-slate-950 text-indigo-400 border border-slate-900 hover:border-indigo-500/40 text-xs font-semibold px-4 py-2.5 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer shadow-sm"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Quick Seed Demo</span>
            </button>

            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileUpload}
              className="hidden"
              accept=".pdf"
            />
            
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors flex items-center gap-2 shadow-sm disabled:opacity-50 cursor-pointer"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Processing RFP...</span>
                </>
              ) : (
                <>
                  <UploadCloud className="w-3.5 h-3.5" />
                  <span>Upload RFP PDF</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Upload Ingestion Wizard (Interactive Progress Bar) */}
        <AnimatePresence>
          {uploading && (
            <motion.div
              initial={{ opacity: 0, height: 0, marginBottom: 0 }}
              animate={{ opacity: 1, height: "auto", marginBottom: 24 }}
              exit={{ opacity: 0, height: 0, marginBottom: 0 }}
              className="bg-[#030509] border border-indigo-500/20 p-5 rounded-2xl space-y-3 overflow-hidden shadow-lg shadow-indigo-500/5"
            >
              <div className="flex justify-between items-start">
                <div className="space-y-0.5">
                  <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">Ingestion Pipeline Active</span>
                  <h4 className="text-xs font-bold text-white truncate max-w-md">{activeFileName}</h4>
                </div>
                <span className="font-mono text-xs font-bold text-indigo-400">{uploadProgress}%</span>
              </div>

              {/* Progress track */}
              <div className="w-full h-1.5 bg-slate-950 rounded-full overflow-hidden border border-slate-900">
                <motion.div 
                  className="h-full bg-gradient-to-r from-indigo-500 to-fuchsia-500 rounded-full"
                  initial={{ width: "0%" }}
                  animate={{ width: `${uploadProgress}%` }}
                  transition={{ duration: 0.3 }}
                />
              </div>

              <div className="flex items-center gap-2 text-[10px] text-slate-500">
                <Loader2 className="w-3 h-3 text-indigo-400 animate-spin shrink-0" />
                <span className="italic">{uploadStep}</span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Ingest Catalog Grid */}
        {loading ? (
          /* Visual Shimmer skeleton grid loader */
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((idx) => (
              <div key={idx} className="bg-[#030509] border border-slate-950 rounded-xl p-5 h-44 flex flex-col justify-between animate-pulse">
                <div>
                  <div className="flex justify-between items-center mb-4">
                    <div className="w-16 h-3 bg-slate-950 rounded" />
                    <div className="w-12 h-4 bg-slate-950 rounded-full" />
                  </div>
                  <div className="w-full h-4 bg-slate-950 rounded mb-2" />
                  <div className="w-2/3 h-4 bg-slate-950 rounded" />
                </div>
                <div className="flex justify-between items-center border-t border-slate-950 pt-4 mt-6">
                  <div className="w-20 h-3 bg-slate-950 rounded" />
                  <div className="w-6 h-6 bg-slate-950 rounded-full" />
                </div>
              </div>
            ))}
          </div>
        ) : rfps.length === 0 ? (
          /* Premium Empty State card */
          <motion.div 
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            className="relative bg-[#030509] border border-slate-900 rounded-2xl p-16 text-center shadow-lg overflow-hidden group"
          >
            {/* Radial glow highlight */}
            <div className="absolute inset-0 bg-radial-gradient from-indigo-500/5 via-transparent to-transparent opacity-60 pointer-events-none" />

            <div className="relative z-10 max-w-md mx-auto">
              <div className="w-14 h-14 bg-slate-950 border border-slate-900 rounded-2xl flex items-center justify-center mx-auto mb-6 shadow-inner">
                <UploadCloud className="w-6 h-6 text-indigo-400 animate-pulse" />
              </div>
              
              <h3 className="text-sm font-bold text-white mb-2">No RFP documents ingested yet</h3>
              <p className="text-slate-550 text-xs leading-relaxed mb-6">
                Drag and drop your solicitation PDF file directly onto this screen, or upload a file from your computer. We'll automatically break down instructions, deadlines, and mandatory checklists.
              </p>
              
              <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
                <button 
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full sm:w-auto bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors cursor-pointer"
                >
                  Browse local PDF
                </button>
                <button 
                  onClick={handleSeedDemo}
                  className="w-full sm:w-auto bg-black hover:bg-slate-950 text-indigo-400 border border-slate-900 hover:border-indigo-500/20 text-xs font-semibold px-4 py-2.5 rounded-lg transition-colors flex items-center justify-center gap-1 cursor-pointer"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Use Sample Telemetry RFP</span>
                </button>
              </div>
            </div>
          </motion.div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            <AnimatePresence mode="popLayout">
              {rfps.map((rfp) => (
                <motion.div 
                  key={rfp.id}
                  layoutId={rfp.id}
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  transition={{ duration: 0.2 }}
                  className="bg-[#030509] border border-slate-900 hover:border-slate-800 rounded-xl p-5 flex flex-col justify-between transition-all duration-300 hover:shadow-lg hover:shadow-indigo-500/5 relative group"
                >
                  <div>
                    {/* Top Stats Metadata */}
                    <div className="flex justify-between items-center mb-4">
                      <span className="text-[9px] font-mono text-slate-550">
                        {new Date(rfp.created_at).toLocaleDateString()}
                      </span>
                      
                      {rfp.status === "parsing" && (
                        <span className="bg-amber-500/10 border border-amber-500/20 text-amber-400 text-[9px] font-semibold px-2 py-0.5 rounded-full flex items-center gap-1.5 animate-pulse">
                          <Loader2 className="w-2.5 h-2.5 animate-spin" />
                          <span>Parsing...</span>
                        </span>
                      )}
                      {rfp.status === "completed" && (
                        <span className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-[9px] font-semibold px-2 py-0.5 rounded-full flex items-center gap-1">
                          <CheckCircle2 className="w-2.5 h-2.5" />
                          <span>Analyzed</span>
                        </span>
                      )}
                      {rfp.status === "failed" && (
                        <span className="bg-red-500/10 border border-red-500/20 text-red-400 text-[9px] font-semibold px-2 py-0.5 rounded-full flex items-center gap-1">
                          <AlertCircle className="w-2.5 h-2.5" />
                          <span>Failed</span>
                        </span>
                      )}
                    </div>

                    <h3 className="text-xs font-bold text-white mb-2 line-clamp-2 leading-relaxed" title={rfp.title}>
                      {rfp.title}
                    </h3>
                    
                    {rfp.parsed_sections && (
                      <p className="text-[10px] text-slate-500 font-mono">
                        Extracted {rfp.parsed_sections.length} layout sections
                      </p>
                    )}
                  </div>

                  <div className="flex items-center justify-between mt-6 pt-4 border-t border-slate-900/60">
                    {rfp.status === "completed" ? (
                      <Link
                        href={`/dashboard/rfps/${rfp.id}`}
                        className="text-[11px] font-bold text-indigo-400 hover:text-indigo-300 transition-colors flex items-center gap-0.5"
                      >
                        <span>Open Workspace</span>
                        <ArrowUpRight className="w-3 h-3 animate-pulse" />
                      </Link>
                    ) : (
                      <span className="text-[10px] text-slate-550 select-none flex items-center gap-1">
                        <Loader2 className="w-3 h-3 animate-spin text-amber-500" />
                        <span>Structuring document...</span>
                      </span>
                    )}

                    <button
                      onClick={(e) => handleDeleteRFP(rfp.id, e, rfp.title)}
                      className="text-slate-500 hover:text-red-400 transition-colors p-1 cursor-pointer"
                      title="Delete RFP"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </main>
    </div>
  );
}
