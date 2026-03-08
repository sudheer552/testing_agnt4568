'use client'

import { useState, useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
import { Search, Loader2, LogOut, FileText, Send, User, Bot, ChevronRight } from 'lucide-react'

interface Message {
    role: 'user' | 'assistant'
    content: string
    sources?: any[]
}

export default function Home() {
    const [query, setQuery] = useState('')
    const [messages, setMessages] = useState<Message[]>([
        {
            role: 'assistant',
            content: "Hi, this is Sudheer, your DPE virtual agent. Please let me know your queries."
        }
    ])
    const [loading, setLoading] = useState(false)
    const [user, setUser] = useState<any>(null)
    const router = useRouter()
    const messagesEndRef = useRef<HTMLDivElement>(null)

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    useEffect(() => {
        const token = localStorage.getItem('token')
        if (!token) {
            router.push('/login')
            return
        }

        fetch(`/api/users/current_user`, {
            headers: { 'Authorization': `Bearer ${token}` }
        })
            .then(res => {
                if (!res.ok) throw new Error('Auth failed')
                return res.json()
            })
            .then(data => setUser(data))
            .catch(() => {
                localStorage.removeItem('token')
                router.push('/login')
            })
    }, [router])

    const handleSearch = async (e: React.FormEvent) => {
        e.preventDefault()
        if (!query.trim() || loading) return

        const userMessage: Message = { role: 'user', content: query }
        setMessages(prev => [...prev, userMessage])
        setQuery('')
        setLoading(true)

        const assistantMessage: Message = { role: 'assistant', content: '' }
        setMessages(prev => [...prev, assistantMessage])

        try {
            const token = localStorage.getItem('token')
            const response = await fetch(`/api/rag/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ query_text: query })
            })

            if (!response.ok) throw new Error('Query failed')

            const reader = response.body?.getReader()
            const decoder = new TextDecoder()
            let accumulatedContent = ''
            let sources: any[] = []

            if (reader) {
                while (true) {
                    const { done, value } = await reader.read()
                    if (done) break

                    const chunk = decoder.decode(value, { stream: true })
                    const lines = chunk.split('\n\n')

                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const data = JSON.parse(line.slice(6))
                            if (data.sources) {
                                sources = data.sources
                            } else if (data.text) {
                                accumulatedContent += data.text
                                setMessages(prev => {
                                    const newMessages = [...prev]
                                    newMessages[newMessages.length - 1] = {
                                        ...newMessages[newMessages.length - 1],
                                        content: accumulatedContent,
                                        sources: sources
                                    }
                                    return newMessages
                                })
                            } else if (data.error) {
                                throw new Error(data.error)
                            }
                        }
                    }
                }
            }
        } catch (err) {
            console.error(err)
            setMessages(prev => {
                const newMessages = [...prev]
                newMessages[newMessages.length - 1].content = "Sorry, an error occurred while fetching the answer."
                return newMessages
            })
        } finally {
            setLoading(false)
        }
    }

    const logout = () => {
        localStorage.removeItem('token')
        router.push('/login')
    }

    if (!user) return <div className="min-h-screen flex items-center justify-center bg-slate-50"><Loader2 className="w-8 h-8 animate-spin text-blue-600" /></div>

    return (
        <div className="flex flex-col h-screen bg-slate-50">
            {/* Header */}
            <header className="bg-white border-b border-slate-200 shrink-0">
                <div className="max-w-5xl mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-lg">
                            C
                        </div>
                        <h1 className="text-xl font-semibold text-slate-800 tracking-tight">Data Platform Enablement AI</h1>
                    </div>
                    <div className="flex items-center gap-4">
                        <span className="text-sm font-medium text-slate-600 bg-slate-100 px-3 py-1.5 rounded-full">
                            {user.username}
                        </span>
                        <button
                            onClick={logout}
                            className="p-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-full transition-colors"
                            title="Logout"
                        >
                            <LogOut className="w-5 h-5" />
                        </button>
                    </div>
                </div>
            </header>

            {/* Chat Area */}
            <main className="flex-1 overflow-y-auto p-6">
                <div className="max-w-3xl mx-auto space-y-8 pb-24">
                    {messages.length === 0 ? (
                        <div className="h-full flex flex-col items-center justify-center mt-20 text-center space-y-4">
                            <div className="w-16 h-16 bg-blue-100 rounded-2xl flex items-center justify-center text-blue-600 mb-2">
                                <Bot className="w-8 h-8" />
                            </div>
                            <h2 className="text-2xl font-bold text-slate-800">How can I help you today?</h2>
                            <p className="text-slate-500 max-w-sm">Ask anything about your Confluence spaces and I'll find the answers for you.</p>
                        </div>
                    ) : (
                        messages.map((message, idx) => (
                            <div key={idx} className={`flex gap-4 ${message.role === 'user' ? 'justify-end' : 'justify-start'} animate-in fade-in slide-in-from-bottom-2 duration-300`}>
                                {message.role === 'assistant' && (
                                    <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white shrink-0 shadow-sm mt-1">
                                        <Bot className="w-5 h-5" />
                                    </div>
                                )}
                                <div className={`flex flex-col gap-2 max-w-[85%] ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
                                    <div className={`px-4 py-3 rounded-2xl shadow-sm text-sm md:text-base ${message.role === 'user'
                                        ? 'bg-blue-600 text-white rounded-tr-none'
                                        : 'bg-white border border-slate-200 text-slate-800 rounded-tl-none'
                                        }`}>
                                        {message.content === '' && loading && idx === messages.length - 1 ? (
                                            <div className="flex gap-1 py-1">
                                                <div className="w-2 h-2 bg-slate-300 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                                                <div className="w-2 h-2 bg-slate-300 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                                                <div className="w-2 h-2 bg-slate-300 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                                            </div>
                                        ) : (
                                            <div className="prose prose-slate prose-p:leading-relaxed whitespace-pre-wrap">
                                                {message.content}
                                            </div>
                                        )}
                                    </div>
                                    {message.sources && message.sources.length > 0 && (
                                        <div className="mt-2 flex flex-wrap gap-2 animate-in fade-in slide-in-from-top-1 duration-500">
                                            {Array.from(new Map(message.sources.map(s => [s.page_id, s])).values()).map((source: any, i) => (
                                                <div key={i} className="flex items-center gap-1.5 bg-slate-100 border border-slate-200 px-2 py-1 rounded-md text-[10px] uppercase font-bold text-slate-500">
                                                    <FileText className="w-3 h-3" />
                                                    {source.title}
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                                {message.role === 'user' && (
                                    <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center text-white shrink-0 shadow-sm mt-1">
                                        <User className="w-5 h-5" />
                                    </div>
                                )}
                            </div>
                        ))
                    )}
                    <div ref={messagesEndRef} />
                </div>
            </main>

            {/* Input Area */}
            <div className="bg-gradient-to-t from-slate-50 via-slate-50 to-transparent pt-10 pb-6 px-6 fixed bottom-0 left-0 right-0 pointer-events-none">
                <div className="max-w-3xl mx-auto pointer-events-auto">
                    <form onSubmit={handleSearch} className="relative group shadow-lg rounded-2xl overflow-hidden">
                        <input
                            type="text"
                            className="block w-full pl-6 pr-14 py-4 bg-white border-0 text-lg focus:ring-2 focus:ring-blue-500 outline-none transition-all placeholder:text-slate-400"
                            placeholder={loading ? "Assistant is typing..." : "Type your message..."}
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                        />
                        <button
                            type="submit"
                            disabled={loading || !query.trim()}
                            className="absolute inset-y-2 right-2 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white font-medium rounded-xl transition-all flex items-center justify-center"
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                        </button>
                    </form>
                    <p className="text-[10px] text-center text-slate-400 mt-3 uppercase tracking-widest font-semibold">
                        AI can make mistakes. Verify important information.
                    </p>
                </div>
            </div>
        </div>
    )
}
