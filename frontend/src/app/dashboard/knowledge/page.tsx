"use client";

import React, { useState, useEffect, useRef } from "react";
import DashboardNav from "@/components/dashboard/nav";
import { api } from "@/lib/api-client";
import { useToast } from "@/components/toast";
import { 
  UploadCloud, 
  Database, 
  Trash2, 
  Loader2, 
  CheckCircle2, 
  AlertCircle, 
  FileText,
  Sparkles,
  ArrowRight
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export default function KnowledgeBasePage() {
  const [assets, setAssets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [category, setCategory] = useState("past_proposal");
  
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { success, error, info } = useToast();

  const fetchAssets = async () => {
    try {
      const data = await api.knowledge.list();
      setAssets(data);
    } catch (err) {
      console.error("Failed to fetch knowledge base", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAssets();
  }, []);

  // Poll indexing status if any asset is currently 'pending'
  useEffect(() => {
    const hasPending = assets.some(a => a.embedding_status === "pending");
    if (!hasPending) return;

    const interval = setInterval(() => {
      fetchAssets();
    }, 4000);

    return () => clearInterval(interval);
  }, [assets]);

  const processFile = async (file: File) => {
    if (!file.name.endsWith(".pdf") && !file.name.endsWith(".txt")) {
      error("Only PDF and TXT documents are supported.");
      return;
    }

    setUploading(true);
    info(`Uploading reference: "${file.name}" to vector database...`);

    try {
      await api.knowledge.upload(file, category);
      await fetchAssets();
      success(`Successfully uploaded and vectorized: ${file.name}`);
    } catch (err: any) {
      error(err.message || "Failed to upload knowledge base document.");
    } finally {
      setUploading(false);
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
    info("Seeding knowledge library with mock corporate credentials...");
    try {
      await api.knowledge.seed();
      await fetchAssets();
      success("Successfully seeded corporate references, resume CVs, and SLA boilerplate documents!");
    } catch (err: any) {
      error(err.message || "Failed to seed knowledge base.");
    }
  };

  const handleDeleteAsset = async (id: string, title: string, e: React.MouseEvent) => {
    e.preventDefault();
    if (!confirm(`Are you sure you want to delete "${title}" and clear its vector embeddings?`)) return;

    try {
      await api.knowledge.delete(id);
      setAssets(assets.filter((asset) => asset.id !== id));
      success(`Resource "${title}" removed from database and vector store.`);
    } catch (err) {
      error("Failed to delete resource.");
    }
  };

  const categories = [
    { value: "past_proposal", label: "Past Bids & Proposals" },
    { value: "case_study", label: "Case Studies & Projects" },
    { value: "resume", label: "Staff Bios & Resumes" },
    { value: "boilerplates", label: "Corporate Boilerplates" }
  ];

  return (
    <div 
      className="flex bg-[#000000] min-h-screen text-slate-200 font-sans"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <DashboardNav />

      {/* Drag & Drop Visual Overlay */}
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
                <Database className="w-10 h-10 text-indigo-400" />
              </div>
              <h2 className="text-lg font-bold text-white">Drop file to index into library</h2>
              <p className="text-xs text-indigo-400 font-mono">
                Uploading to category: {categories.find(c => c.value === category)?.label}
              </p>
              <p className="text-[10px] text-slate-550 max-w-xs mx-auto">
                Supports PDF and TXT references. Content is parsed and stored in ChromaDB vector store.
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <main className="flex-1 p-8 overflow-y-auto max-w-6xl mx-auto flex flex-col justify-start w-full">
        
        {/* Header Section */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-8">
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">Knowledge Library</h1>
            <p className="text-xs text-slate-550 mt-1">
              Upload past successful bids, bios, and references to feed the RAG generators
            </p>
          </div>

          <div className="flex items-center gap-3 w-full md:w-auto justify-end">
            <button
              onClick={handleSeedDemo}
              className="bg-black hover:bg-slate-950 text-indigo-400 border border-slate-900 hover:border-indigo-500/40 text-xs font-semibold px-4 py-2.5 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer shadow-sm shrink-0"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Seed Demo Data</span>
            </button>

            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="bg-black border border-slate-900 rounded-lg px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500 font-semibold"
            >
              {categories.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
            
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileUpload}
              className="hidden"
              accept=".pdf,.txt"
            />
            
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors flex items-center gap-2 shadow-sm disabled:opacity-50 cursor-pointer shrink-0"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Indexing Vectors...</span>
                </>
              ) : (
                <>
                  <UploadCloud className="w-3.5 h-3.5" />
                  <span>Upload Resource</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Knowledge Library lists */}
        {loading ? (
          /* Shimmer skeletons */
          <div className="space-y-8 animate-pulse">
            {[1, 2].map((group) => (
              <div key={group} className="space-y-3">
                <div className="w-40 h-3.5 bg-slate-950 rounded mb-2" />
                <div className="grid md:grid-cols-2 gap-4">
                  {[1, 2].map((idx) => (
                    <div key={idx} className="bg-[#030509] border border-slate-950 rounded-xl p-4.5 h-16" />
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : assets.length === 0 ? (
          /* Premium Empty State */
          <motion.div 
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            className="relative bg-[#030509] border border-slate-900 rounded-2xl p-16 text-center shadow-lg overflow-hidden group"
          >
            <div className="absolute inset-0 bg-radial-gradient from-indigo-500/5 via-transparent to-transparent opacity-60 pointer-events-none" />

            <div className="relative z-10 max-w-md mx-auto">
              <div className="w-14 h-14 bg-slate-950 border border-slate-900 rounded-2xl flex items-center justify-center mx-auto mb-6 shadow-inner">
                <Database className="w-6 h-6 text-indigo-400" />
              </div>
              
              <h3 className="text-sm font-bold text-white mb-2">Your knowledge base is empty</h3>
              <p className="text-slate-550 text-xs leading-relaxed mb-6">
                Upload past proposals, employee profiles, technical documents, and SLA guidelines. The AI co-writer relies on this index to pull exact evidence details and inject compliant metrics.
              </p>
              
              <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
                <button 
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full sm:w-auto bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2.5 rounded-lg transition-colors cursor-pointer"
                >
                  Browse PDF/TXT
                </button>
                <button 
                  onClick={handleSeedDemo}
                  className="w-full sm:w-auto bg-black hover:bg-slate-950 text-indigo-400 border border-slate-900 hover:border-indigo-500/20 text-xs font-semibold px-4 py-2.5 rounded-lg transition-colors flex items-center justify-center gap-1 cursor-pointer"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Seed Mock References</span>
                </button>
              </div>
            </div>
          </motion.div>
        ) : (
          <div className="space-y-8">
            {categories.map((cat) => {
              const catAssets = assets.filter((a) => a.category === cat.value);
              if (catAssets.length === 0) return null;
              
              return (
                <div key={cat.value} className="space-y-3">
                  <h3 className="text-[10px] font-bold text-slate-500 uppercase tracking-widest border-b border-slate-900/60 pb-2">
                    {cat.label} ({catAssets.length})
                  </h3>
                  
                  <div className="grid md:grid-cols-2 gap-4">
                    <AnimatePresence mode="popLayout">
                      {catAssets.map((asset) => (
                        <motion.div 
                          key={asset.id}
                          layoutId={asset.id}
                          initial={{ opacity: 0, scale: 0.98 }}
                          animate={{ opacity: 1, scale: 1 }}
                          exit={{ opacity: 0, scale: 0.95 }}
                          className="bg-[#030509] border border-slate-900 hover:border-slate-850 rounded-xl p-4.5 flex justify-between items-center transition-all duration-300 hover:shadow-lg hover:shadow-indigo-500/5"
                        >
                          <div className="min-w-0 pr-4 flex items-center gap-3">
                            <div className="w-9 h-9 bg-slate-950 border border-slate-900 rounded-lg flex items-center justify-center text-slate-400 shrink-0 shadow-inner">
                              <FileText className="w-4 h-4 text-indigo-450" />
                            </div>
                            <div className="min-w-0">
                              <h4 className="text-xs font-bold text-white truncate max-w-[200px] sm:max-w-sm" title={asset.title}>
                                {asset.title}
                              </h4>
                              <span className="text-[9px] font-mono text-slate-550 mt-1 block">
                                Ingested: {new Date(asset.created_at).toLocaleDateString()}
                              </span>
                            </div>
                          </div>

                          <div className="flex items-center space-x-3.5 shrink-0">
                            {asset.embedding_status === "pending" && (
                              <span className="text-[9px] text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2.5 py-0.5 rounded-full flex items-center gap-1.5 animate-pulse font-semibold">
                                <Loader2 className="w-2.5 h-2.5 animate-spin" />
                                <span>Vectorizing...</span>
                              </span>
                            )}
                            {asset.embedding_status === "processed" && (
                              <span className="text-[9px] text-emerald-450 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full flex items-center gap-1 font-semibold">
                                <CheckCircle2 className="w-2.5 h-2.5" />
                                <span>Indexed</span>
                              </span>
                            )}
                            {asset.embedding_status === "failed" && (
                              <span className="text-[9px] text-red-400 bg-red-500/10 border border-red-500/20 px-2 py-0.5 rounded-full flex items-center gap-1 font-semibold">
                                <AlertCircle className="w-2.5 h-2.5" />
                                <span>Failed</span>
                              </span>
                            )}

                            <button
                              onClick={(e) => handleDeleteAsset(asset.id, asset.title, e)}
                              className="text-slate-500 hover:text-red-400 transition-colors p-1 cursor-pointer"
                              title="Delete Reference Asset"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </motion.div>
                      ))}
                    </AnimatePresence>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
