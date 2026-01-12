import { useState, useRef, useEffect } from 'react';
import { Send, ChevronDown, ChevronUp, Clock, FileText, Sparkles, MessageSquare } from 'lucide-react';
import { Button, Textarea } from '../components/ui';
import { useChat } from '../hooks/useRag';
import type { Message, Source } from '../types/api';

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
                    <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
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
                    <p className="whitespace-pre-wrap leading-relaxed">{content}<span className="animate-pulse text-slate-400">▌</span></p>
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

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e as unknown as React.FormEvent);
        }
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

            {/* Input */}
            <div className="border-t border-slate-200 dark:border-slate-800 px-6 py-4 bg-slate-50 dark:bg-slate-900/50">
                <form onSubmit={handleSubmit} className="flex gap-3 max-w-4xl mx-auto">
                    <div className="flex-1">
                        <Textarea
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Ask a question about your documents..."
                            rows={1}
                        />
                    </div>
                    <Button
                        type="submit"
                        disabled={!input.trim() || isLoading}
                    >
                        <Send className="w-5 h-5" />
                    </Button>
                </form>
            </div>
        </div>
    );
}
