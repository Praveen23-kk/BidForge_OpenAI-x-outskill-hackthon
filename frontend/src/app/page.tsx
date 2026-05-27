"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { 
  ArrowRight, 
  FileText, 
  ShieldCheck, 
  Database, 
  Sparkles, 
  Download, 
  CheckCircle,
  FileDown,
  Layers,
  ArrowUpRight
} from "lucide-react";

export default function LandingPage() {
  const containerVariants: any = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.15,
        delayChildren: 0.1
      }
    }
  };

  const itemVariants: any = {
    hidden: { y: 20, opacity: 0 },
    visible: {
      y: 0,
      opacity: 1,
      transition: { type: "spring", stiffness: 100, damping: 15 }
    }
  };

  const logoAnimation = {
    initial: { scale: 0.8, opacity: 0 },
    animate: { scale: 1, opacity: 1, transition: { duration: 0.5, ease: "easeOut" } }
  };

  return (
    <div className="min-h-screen bg-[#000000] text-slate-200 overflow-x-hidden selection:bg-indigo-500 selection:text-white font-sans">
      
      {/* Premium Tech Grid Overlay */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#0f172a_1px,transparent_1px),linear-gradient(to_bottom,#0f172a_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-30 pointer-events-none" />

      {/* Floating Radial Backlights */}
      <div className="absolute top-0 left-1/4 w-[500px] h-[500px] bg-gradient-to-r from-indigo-550/15 via-purple-550/10 to-transparent rounded-full blur-[100px] pointer-events-none" />
      <div className="absolute top-1/3 right-1/4 w-[600px] h-[600px] bg-gradient-to-l from-fuchsia-550/10 via-indigo-550/5 to-transparent rounded-full blur-[120px] pointer-events-none" />

      {/* Top Banner Message */}
      <div className="relative z-50 bg-gradient-to-r from-indigo-950/40 via-purple-950/40 to-indigo-950/40 border-b border-indigo-900/30 text-center py-2 px-4 text-xs font-medium tracking-wide text-indigo-300 flex items-center justify-center gap-2">
        <span className="bg-indigo-500/20 border border-indigo-500/30 rounded-full px-2 py-0.5 text-[10px] text-indigo-200 font-bold uppercase">Update</span>
        <span>BidForge v1.2 is live with automated DOCX export layouts.</span>
        <ArrowRight className="w-3.5 h-3.5" />
      </div>

      {/* Header Navigation */}
      <header className="sticky top-0 z-40 bg-black/60 backdrop-blur-md border-b border-slate-900">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <motion.div 
            initial="initial"
            animate="animate"
            variants={logoAnimation as any}
            className="flex items-center space-x-3"
          >
            <div className="w-8 h-8 bg-gradient-to-tr from-indigo-500 to-fuchsia-500 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-500/10 border border-indigo-400/20">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-lg tracking-tight text-white flex items-center gap-1.5">
              BidForge <span className="bg-gradient-to-r from-indigo-400 to-fuchsia-400 bg-clip-text text-transparent text-xs font-semibold uppercase tracking-wider">AI</span>
            </span>
          </motion.div>

          <nav className="hidden md:flex items-center space-x-8 text-sm font-medium text-slate-400">
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#demo" className="hover:text-white transition-colors">Interactive Demo</a>
            <a href="#pricing" className="hover:text-white transition-colors">Pricing</a>
          </nav>

          <div className="flex items-center space-x-4">
            <Link 
              href="/login" 
              className="text-sm font-semibold text-slate-400 hover:text-white transition-colors"
            >
              Sign In
            </Link>
            <Link 
              href="/register" 
              className="relative group bg-white hover:bg-slate-100 text-black text-xs font-bold px-4 py-2 rounded-lg transition-all shadow-md overflow-hidden"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="relative z-10 max-w-7xl mx-auto px-6 pt-20 md:pt-28 pb-16">
        <motion.div 
          initial="hidden"
          animate="visible"
          variants={containerVariants}
          className="text-center max-w-4xl mx-auto mb-20"
        >
          {/* Header Pill */}
          <motion.div 
            variants={itemVariants}
            className="inline-flex items-center space-x-2 bg-slate-950 border border-indigo-500/25 rounded-full px-3.5 py-1.5 mb-8 shadow-inner shadow-indigo-500/5 hover:border-indigo-500/40 transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Autonomous RFP Automation</span>
          </motion.div>
          
          {/* Main Title */}
          <motion.h1 
            variants={itemVariants}
            className="text-5xl sm:text-6xl md:text-7xl font-extrabold tracking-tight mb-8 leading-[1.08] text-white"
          >
            Win more proposals.<br />
            <span className="bg-gradient-to-r from-indigo-300 via-purple-300 to-fuchsia-300 bg-clip-text text-transparent">
              Write less boilerplate.
            </span>
          </motion.h1>
          
          {/* Description */}
          <motion.p 
            variants={itemVariants}
            className="text-base sm:text-lg md:text-xl text-slate-400 max-w-2xl mx-auto leading-relaxed mb-12"
          >
            Ingest complex PDFs, automatically generate strict compliance matrices, and synthesize comprehensive, high-scoring responses using your historical data library.
          </motion.p>

          {/* Action Buttons */}
          <motion.div 
            variants={itemVariants}
            className="flex flex-col sm:flex-row justify-center items-center gap-4"
          >
            <Link 
              href="/register" 
              className="w-full sm:w-auto bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-semibold text-sm px-8 py-3.5 rounded-lg shadow-lg shadow-indigo-500/25 transition-all flex items-center justify-center gap-2 border border-indigo-400/20"
            >
              <span>Start Forging Free</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <a 
              href="#demo" 
              className="w-full sm:w-auto bg-slate-950 border border-slate-900 hover:border-slate-800 text-slate-300 font-semibold text-sm px-8 py-3.5 rounded-lg transition-all flex items-center justify-center gap-2 hover:bg-slate-900/60"
            >
              <span>Watch Interactive Demo</span>
            </a>
          </motion.div>
        </motion.div>

        {/* Dashboard Visual Mock (Vercel-style Premium Mock) */}
        <motion.div 
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.5, type: "spring" }}
          id="demo"
          className="relative max-w-5xl mx-auto"
        >
          {/* Border Glow Container */}
          <div className="absolute -inset-0.5 bg-gradient-to-r from-indigo-500 to-fuchsia-500 rounded-2xl opacity-10 blur-xl group-hover:opacity-20 transition-all pointer-events-none" />
          
          <div className="relative bg-[#05070a] border border-slate-900 rounded-2xl shadow-2xl overflow-hidden">
            {/* Header / Mac Window Controls */}
            <div className="bg-[#090d16]/80 px-5 h-12 flex items-center justify-between border-b border-slate-900">
              <div className="flex space-x-2">
                <div className="w-3 h-3 bg-red-500/20 border border-red-500/35 rounded-full" />
                <div className="w-3 h-3 bg-yellow-500/20 border border-yellow-500/35 rounded-full" />
                <div className="w-3 h-3 bg-green-500/20 border border-green-500/35 rounded-full" />
              </div>
              <div className="bg-black/40 border border-slate-900 rounded-md px-3.5 py-1 text-[10px] text-slate-500 font-mono tracking-wide">
                app.bidforge.ai/dashboard/proposals/gov-cloud-9023
              </div>
              <div className="w-12" />
            </div>

            {/* Split Workspace View */}
            <div className="grid md:grid-cols-3 min-h-[480px] text-xs">
              
              {/* Left Column: Parsed Outline */}
              <div className="border-r border-slate-900/80 p-5 bg-[#070b13]/60 space-y-4">
                <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5 text-indigo-400" />
                  <span>RFP Outline Structure</span>
                </div>
                
                <div className="space-y-2">
                  <div className="p-3 bg-slate-950/80 border border-slate-900 rounded-lg flex items-center justify-between">
                    <span className="font-semibold text-slate-200">1.0 Scope of Work</span>
                    <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  </div>
                  <div className="p-3 bg-slate-900/40 border border-indigo-500/25 rounded-lg flex items-center justify-between">
                    <span className="font-semibold text-indigo-300">2.0 Technical Approach</span>
                    <span className="w-2 h-2 rounded-full bg-indigo-500 animate-pulse" />
                  </div>
                  <div className="p-3 bg-slate-950/40 border border-slate-950 rounded-lg flex items-center justify-between text-slate-500">
                    <span>3.0 Past Performance</span>
                    <span className="w-2 h-2 rounded-full bg-slate-800" />
                  </div>
                  <div className="p-3 bg-slate-950/40 border border-slate-950 rounded-lg flex items-center justify-between text-slate-500">
                    <span>4.0 Budget Summary</span>
                    <span className="w-2 h-2 rounded-full bg-slate-800" />
                  </div>
                </div>
              </div>

              {/* Middle Column: Active RAG Workspace */}
              <div className="md:col-span-2 p-6 flex flex-col justify-between space-y-6">
                <div>
                  <div className="flex justify-between items-start mb-4">
                    <div>
                      <h4 className="font-bold text-sm text-white flex items-center gap-1.5">
                        <Sparkles className="w-4 h-4 text-fuchsia-400" />
                        <span>Section 2.0: Technical Approach</span>
                      </h4>
                      <p className="text-slate-500 text-[11px] mt-1">SOW instructions: Describe cloud migration stages.</p>
                    </div>
                    <span className="text-[10px] text-fuchsia-400 bg-fuchsia-500/10 border border-fuchsia-500/20 px-2 py-0.5 rounded-full font-medium">
                      RAG Active
                    </span>
                  </div>

                  <div className="bg-[#030509] border border-slate-900 rounded-xl p-4.5 font-mono text-[11px] leading-relaxed text-slate-400 select-none min-h-[220px]">
                    <span className="text-indigo-400">### 2.1 Proposed Cloud Migration Methodology</span>
                    <br /><br />
                    <span>Our migration architecture features four structured milestones sourced from historic proposal frameworks:</span>
                    <br /><br />
                    <span className="text-slate-350">- **Phase 1: Discovery & Audit**: Auto-scanning existing virtual network containers...</span>
                    <br />
                    <span className="text-slate-350">- **Phase 2: Target Scaffolding**: Scripting terraform environments cleanly...</span>
                    <br />
                    <span className="text-slate-350">- **Phase 3: Live Pilot Run**: Safe synchronization migrations...</span>
                  </div>
                </div>

                {/* Audit Actions Bar */}
                <div className="flex justify-between items-center bg-slate-950/50 border border-slate-900 p-3 rounded-lg">
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-4 h-4 text-emerald-400" />
                    <span className="text-[11px] text-slate-400">No unresolved compliance gaps</span>
                  </div>
                  <button className="bg-slate-900 border border-slate-800 text-slate-300 text-[10px] font-bold px-3 py-1.5 rounded-md flex items-center gap-1 hover:border-slate-700">
                    <FileDown className="w-3.5 h-3.5" />
                    <span>Download DOCX</span>
                  </button>
                </div>
              </div>

            </div>
          </div>
        </motion.div>

        {/* Feature Grid Section */}
        <section id="features" className="py-24 max-w-7xl mx-auto border-t border-slate-950 mt-12">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white mb-4">
              Designed for modern procurement teams.
            </h2>
            <p className="text-slate-400 max-w-xl mx-auto text-sm">
              We leverage semantic search and context auditing to compile proposal answers.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Box 1 */}
            <div className="bg-[#030509] border border-slate-900 hover:border-slate-800 p-8 rounded-xl transition-all relative overflow-hidden group">
              <div className="w-10 h-10 bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 rounded-lg flex items-center justify-center mb-6">
                <FileText className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white mb-2.5">Structure Outline Extraction</h3>
              <p className="text-slate-400 text-xs leading-relaxed">
                PDF layouts are mapped by our chunking service, letting you jump to key sections instantly.
              </p>
            </div>

            {/* Box 2 */}
            <div className="bg-[#030509] border border-slate-900 hover:border-slate-800 p-8 rounded-xl transition-all relative overflow-hidden group">
              <div className="w-10 h-10 bg-purple-500/10 border border-purple-500/20 text-purple-400 rounded-lg flex items-center justify-center mb-6">
                <Database className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white mb-2.5">RAG historical knowledge</h3>
              <p className="text-slate-400 text-xs leading-relaxed">
                Search, index, and retrieve reference content from past successful tenders inside ChromaDB.
              </p>
            </div>

            {/* Box 3 */}
            <div className="bg-[#030509] border border-slate-900 hover:border-slate-800 p-8 rounded-xl transition-all relative overflow-hidden group">
              <div className="w-10 h-10 bg-fuchsia-500/10 border border-fuchsia-500/20 text-fuchsia-400 rounded-lg flex items-center justify-center mb-6">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white mb-2.5">Strict Compliance Audit</h3>
              <p className="text-slate-400 text-xs leading-relaxed">
                Audit drafts in real-time against extracted regulations to pinpoint gaps before final submission.
              </p>
            </div>
          </div>
        </section>

        {/* Pricing Segment */}
        <section id="pricing" className="py-16 max-w-4xl mx-auto border-t border-slate-950 text-center">
          <div className="inline-flex items-center space-x-1.5 bg-slate-950 border border-indigo-500/15 rounded-full px-3 py-1 mb-4 text-[10px] font-bold text-slate-400 tracking-wider">
            <span>TRANSPARENT VALUE</span>
          </div>
          
          <h2 className="text-3xl font-extrabold text-white mb-4">Start free. Pay as you scale.</h2>
          <p className="text-slate-400 text-xs max-w-sm mx-auto mb-10">
            No credit card required. Upgrade anytime to unlock custom vector domains.
          </p>

          <div className="bg-[#030509] border border-slate-900 rounded-2xl max-w-md mx-auto p-8 relative overflow-hidden text-left">
            <div className="absolute top-0 right-0 bg-indigo-500/15 border-b border-l border-indigo-500/25 rounded-bl-xl px-3.5 py-1 text-[10px] font-bold text-indigo-300">
              POPULAR
            </div>
            
            <h3 className="text-lg font-bold text-white mb-2">MVP Free Tier</h3>
            <p className="text-slate-400 text-xs mb-6">Perfect for testing automatic RFP ingestion pipelines.</p>
            
            <div className="flex items-baseline gap-1 mb-8">
              <span className="text-4xl font-extrabold text-white">$0</span>
              <span className="text-slate-500 text-xs">/ forever</span>
            </div>

            <ul className="space-y-3.5 text-xs text-slate-300 mb-8">
              <li className="flex items-center gap-2.5">
                <CheckCircle className="w-4 h-4 text-indigo-400 shrink-0" />
                <span>Upload up to 5 RFP PDFs</span>
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle className="w-4 h-4 text-indigo-400 shrink-0" />
                <span>Basic outline structure parsing</span>
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle className="w-4 h-4 text-indigo-400 shrink-0" />
                <span>RAG proposals generation drafts</span>
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle className="w-4 h-4 text-indigo-400 shrink-0" />
                <span>Standard DOCX export format</span>
              </li>
            </ul>

            <Link 
              href="/register"
              className="w-full bg-white hover:bg-slate-100 text-black font-bold text-xs py-3 rounded-lg flex items-center justify-center gap-2.5 transition-colors shadow-md shadow-white/5"
            >
              <span>Register Free Account</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-950 py-10 bg-[#000000] relative z-10">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row justify-between items-center text-xs text-slate-500 gap-4">
          <div className="flex items-center gap-2.5">
            <Sparkles className="w-4 h-4 text-indigo-500" />
            <span>© {new Date().getFullYear()} BidForge AI. All rights reserved.</span>
          </div>
          <div className="flex space-x-6">
            <a href="#" className="hover:text-slate-350 transition-colors">Privacy Policy</a>
            <a href="#" className="hover:text-slate-350 transition-colors">Terms of Service</a>
            <a href="#" className="hover:text-slate-350 transition-colors">Support</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
