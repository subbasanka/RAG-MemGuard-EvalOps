import { useState, useRef, useEffect } from 'react';
import { Send, ChevronDown, ChevronUp, Clock, FileText, Sparkles, MessageSquare, Paperclip, RefreshCw, CheckCircle, XCircle } from 'lucide-react';
import { useAuth } from '@clerk/clerk-react';
import ReactMarkdown from 'react-markdown';
import { useChat } from '../hooks/useRag';
import type { Message, Source } from '../types/api';

/**
 * Clean up source citations from the content for display.
 * Converts [source:filename#page|chunk] to cleaner format or removes them
 * since sources are displayed separately.
 */
function formatContent(content: string): string {
    // Remove or clean source citations like [source:System_Design_Topics.pdf#page1|chunk0]
    return content.replace(/\[source:[^\]]+\]/g, '').trim();
}

function SourceCard({ source, index }: { source: Source; index: number }) {
    const [isExpanded, setIsExpanded] = useState(false);

    return (
        <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 text-sm">
            <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="flex items-center justify-between w-full text-left"
            >
                <div className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-full bg-black dark:bg-white text-white dark:text-black text-xs flex items-center justify-center font-medium">
                        {index}
                    </span>
                    <span className="font-medium text-slate-700 dark:text-slate-300 truncate max-w-[180px]">
                        {source.source}
                    </span>
                    <span className="text-xs text-slate-500">p.{source.page}</span>
                </div>
                <div className="flex items-center gap-2">
                    <span className="text-xs px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                        {(source.score * 100).toFixed(0)}%
                    </span>
                    {isExpanded ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
                </div>
            </button>
            {isExpanded && (
                <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
                    <p className="text-slate-600 dark:text-slate-400 text-xs leading-relaxed">
                        {source.content}
                    </p>
                </div>
            )}
        </div>
    );
}

import remarkGfm from 'remark-gfm';

function MessageBubble({ message }: { message: Message }) {
    const isUser = message.role === 'user';

    return (
        <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[75%] ${isUser ? 'order-2' : ''}`}>
                {!isUser && (
                    <div className="flex items-center gap-2 mb-2">
                        <div className="w-6 h-6 rounded-full bg-black dark:bg-white flex items-center justify-center">
                            <Sparkles className="w-3 h-3 text-white dark:text-black" />
                        </div>
                        <span className="text-xs text-slate-500 font-medium">MemGuard AI</span>
                    </div>
                )}

                <div
                    className={`px-4 py-3 rounded-2xl ${isUser
                        ? 'bg-black dark:bg-white text-white dark:text-black rounded-br-md shadow-lg'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100 rounded-bl-md border border-slate-200 dark:border-slate-700'
                        }`}
                >
                    {isUser ? (
                        <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
                    ) : (
                        <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0.5 prose-table:my-2 prose-th:px-3 prose-th:py-2 prose-td:px-3 prose-td:py-2">
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>{formatContent(message.content)}</ReactMarkdown>
                        </div>
                    )}
                </div>

                {!isUser && message.sources && message.sources.length > 0 && (
                    <div className="mt-3 space-y-2">
                        <div className="flex items-center gap-1.5 text-xs text-slate-500">
                            <FileText className="w-3.5 h-3.5" />
                            <span className="font-medium">{message.sources.length} source(s)</span>
                        </div>
                        {message.sources.map((source, idx) => (
                            <SourceCard key={idx} source={source} index={idx + 1} />
                        ))}
                    </div>
                )}

                {!isUser && message.latency_ms && (
                    <div className="flex items-center gap-1.5 mt-2 text-xs text-slate-500">
                        <Clock className="w-3 h-3" />
                        <span>{message.latency_ms.toFixed(0)}ms</span>
                    </div>
                )}
            </div>
        </div>
    );
}

function StreamingBubble({ content }: { content: string }) {
    return (
        <div className="flex justify-start">
            <div className="max-w-[75%]">
                <div className="flex items-center gap-2 mb-2">
                    <div className="w-6 h-6 rounded-full bg-black dark:bg-white flex items-center justify-center">
                        <Sparkles className="w-3 h-3 text-white dark:text-black" />
                    </div>
                    <span className="text-xs text-slate-500 font-medium">MemGuard AI</span>
                </div>
                <div className="bg-slate-100 dark:bg-slate-800 px-4 py-3 rounded-2xl rounded-bl-md border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-slate-100">
                    <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0.5 prose-table:my-2 prose-th:px-3 prose-th:py-2 prose-td:px-3 prose-td:py-2">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{formatContent(content)}</ReactMarkdown>
                        <span className="animate-pulse text-slate-400">▌</span>
                    </div>
                </div>
            </div>
        </div>
    );
}

function TypingIndicator() {
    return (
        <div className="flex justify-start">
            <div className="max-w-[75%]">
                <div className="flex items-center gap-2 mb-2">
                    <div className="w-6 h-6 rounded-full bg-black dark:bg-white flex items-center justify-center animate-pulse">
                        <Sparkles className="w-3 h-3 text-white dark:text-black" />
                    </div>
                    <span className="text-xs text-slate-500 font-medium">MemGuard AI</span>
                </div>
                <div className="bg-slate-100 dark:bg-slate-800 px-4 py-3.5 rounded-2xl rounded-bl-md border border-slate-200 dark:border-slate-700">
                    <div className="typing-indicator text-slate-400">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
            </div>
        </div>
    );
}

function EmptyState() {
    return (
        <div className="flex flex-col items-center justify-center h-full text-center px-8">
            <div className="w-20 h-20 rounded-2xl bg-black dark:bg-white flex items-center justify-center mb-6 shadow-lg">
                <MessageSquare className="w-10 h-10 text-white dark:text-black" />
            </div>
            <h3 className="text-xl font-semibold text-slate-900 dark:text-white mb-2">
                Start a Conversation
            </h3>
            <p className="text-sm text-slate-500 dark:text-slate-400 max-w-sm leading-relaxed">
                Upload documents and ask questions about their content. I'll find the answers for you.
            </p>
            <div className="flex gap-2 mt-6">
                <div className="px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-xs text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
                    PDF
                </div>
                <div className="px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-xs text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
                    TXT
                </div>
                <div className="px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-xs text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
                    Markdown
                </div>
            </div>
        </div>
    );
}

export function ChatPage() {
    const [input, setInput] = useState('');
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const { messages, sendMessage, isLoading, streamingContent } = useChat();
    const { getToken } = useAuth();

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isLoading, streamingContent]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isLoading) return;
        sendMessage(input);
        setInput('');
    };

    const fileInputRef = useRef<HTMLInputElement>(null);
    const [uploadStatus, setUploadStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle');

    const handleFileUpload = async (file: File) => {
        setUploadStatus('uploading');
        try {
            // Get fresh token from Clerk
            const token = await getToken();

            const formData = new FormData();
            formData.append('file', file);

            // Build headers with auth token
            const headers: Record<string, string> = {};
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }

            const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8005'}/upload`, {
                method: 'POST',
                headers,
                body: formData,
            });

            if (!response.ok) throw new Error('Upload failed');

            setUploadStatus('success');
            setTimeout(() => setUploadStatus('idle'), 3000);
        } catch (error) {
            setUploadStatus('error');
            setTimeout(() => setUploadStatus('idle'), 3000);
        }
    };


    const handleAttachClick = () => {
        fileInputRef.current?.click();
    };

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            handleFileUpload(file);
        }
        // Reset input so same file can be selected again
        e.target.value = '';
    };

    return (
        <div className="flex flex-col h-full">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
                {messages.length === 0 && !streamingContent ? (
                    <EmptyState />
                ) : (
                    messages.map(message => (
                        <MessageBubble key={message.id} message={message} />
                    ))
                )}
                {streamingContent && <StreamingBubble content={streamingContent} />}
                {isLoading && !streamingContent && <TypingIndicator />}
                <div ref={messagesEndRef} />
            </div>

            {/* Upload Status */}
            {uploadStatus !== 'idle' && (
                <div className={`mx-6 mb-2 px-4 py-2 rounded-lg text-sm flex items-center gap-2 ${uploadStatus === 'uploading' ? 'bg-blue-50 dark:bg-blue-500/10 text-blue-600 dark:text-blue-400' :
                    uploadStatus === 'success' ? 'bg-emerald-50 dark:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400' :
                        'bg-red-50 dark:bg-red-500/10 text-red-600 dark:text-red-400'
                    }`}>
                    {uploadStatus === 'uploading' && (
                        <>
                            <RefreshCw className="w-4 h-4 animate-spin" />
                            Uploading and indexing document...
                        </>
                    )}
                    {uploadStatus === 'success' && (
                        <>
                            <CheckCircle className="w-4 h-4" />
                            Document uploaded successfully!
                        </>
                    )}
                    {uploadStatus === 'error' && (
                        <>
                            <XCircle className="w-4 h-4" />
                            Upload failed. Please try again.
                        </>
                    )}
                </div>
            )}

            {/* Input */}
            <div className="border-t border-slate-200 dark:border-slate-800 px-4 py-3 bg-slate-50 dark:bg-slate-900/50">
                <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
                    {/* Hidden file input */}
                    <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,.txt,.md"
                        onChange={handleFileChange}
                        className="hidden"
                    />

                    {/* Unified input bar */}
                    <div className="flex items-center gap-2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-2 py-1 focus-within:ring-2 focus-within:ring-black dark:focus-within:ring-white focus-within:border-transparent transition-all">
                        {/* Attachment button */}
                        <button
                            type="button"
                            onClick={handleAttachClick}
                            disabled={uploadStatus === 'uploading'}
                            className="p-2 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors disabled:opacity-50 flex-shrink-0"
                            title="Attach document (PDF, TXT, MD)"
                        >
                            <Paperclip className="w-5 h-5" />
                        </button>

                        {/* Text input */}
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    handleSubmit(e as unknown as React.FormEvent);
                                }
                            }}
                            placeholder="Ask a question about your documents..."
                            className="flex-1 bg-transparent border-0 outline-none text-slate-900 dark:text-white placeholder-slate-400 py-2 text-sm"
                        />

                        {/* Send button */}
                        <button
                            type="submit"
                            disabled={!input.trim() || isLoading}
                            className="p-2 rounded-lg bg-black dark:bg-white text-white dark:text-black hover:bg-slate-800 dark:hover:bg-slate-200 transition-colors disabled:opacity-30 disabled:cursor-not-allowed flex-shrink-0"
                        >
                            <Send className="w-5 h-5" />
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}
