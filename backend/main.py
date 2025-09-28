from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import google.generativeai as genai
import os
import json
import logging
import time
from datetime import datetime

# Configure Google AI
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Configure logging
import os
log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, 'system_design_ai.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class  UserQuery(BaseModel):
    query: str
    sessionId: str = None
    isFollowUp: bool = False
    phase: str = None

class ClarifyingRequest(BaseModel):
    query: str
    sessionId: str
    phase: str = "clarifying_questions"

class FinalDesignRequest(BaseModel):
    query: str
    clarifyingQuestions: str
    userAnswers: str
    sessionId: str
    phase: str = "final_design"

def parse_response_sections(text):
    """Parse the AI response into structured sections - handles both structured and conversational formats"""
    sections = {}
    current_section = None
    current_content = []
    
    lines = text.split('\n')
    
    # Check if response has traditional section headers
    has_sections = any(line.startswith('## ') for line in lines)
    
    if has_sections:
        # Traditional section-based parsing
        for line in lines:
            if line.startswith('## '):
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = line[3:].strip().lower().replace(' ', '_').replace('-', '_')
                current_content = []
            else:
                # Add content to current section
                if current_section:
                    current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(current_content).strip()
    else:
        # Conversational format - intelligently break into sections
        full_text = text.strip()
        
        # Detect different types of content and categorize
        if any(keyword in full_text.lower() for keyword in ['clarifying questions', 'questions', 'need to understand', 'before we proceed']):
            sections['overview'] = "Interactive System Design Session"
            sections['components'] = full_text
            sections['architecture'] = "Architecture will be designed based on your answers to the clarifying questions."
            sections['technology_stack'] = "Technology choices will be recommended after understanding requirements."
            sections['scalability'] = "Scalability strategies will be discussed once we have the basic design."
            sections['trade_offs'] = "Trade-offs will be explored as we iterate on the design."
        else:
            # Try to extract sections based on content patterns
            sections = extract_conversational_sections(full_text)
    
    # Ensure we have all expected sections
    expected_sections = ['overview', 'architecture', 'components', 'technology_stack', 'scalability', 'trade_offs']
    for section in expected_sections:
        if section not in sections:
            sections[section] = "Will be covered as we progress through the design process."
    
    return sections

def extract_conversational_sections(text):
    """Extract sections from conversational text based on content patterns"""
    sections = {}
    
    # Split text into paragraphs
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    overview_content = []
    architecture_content = []
    components_content = []
    tech_content = []
    scalability_content = []
    tradeoffs_content = []
    
    for para in paragraphs:
        para_lower = para.lower()
        
        # Categorize based on keywords
        if any(keyword in para_lower for keyword in ['mermaid', 'diagram', 'architecture', 'high-level', 'system design']):
            architecture_content.append(para)
        elif any(keyword in para_lower for keyword in ['component', 'service', 'module', 'layer']):
            components_content.append(para)
        elif any(keyword in para_lower for keyword in ['technology', 'tech stack', 'database', 'frontend', 'backend', 'framework']):
            tech_content.append(para)
        elif any(keyword in para_lower for keyword in ['scal', 'performance', 'load', 'throughput', 'latency']):
            scalability_content.append(para)
        elif any(keyword in para_lower for keyword in ['trade-off', 'tradeoff', 'pros', 'cons', 'alternative', 'consideration']):
            tradeoffs_content.append(para)
        else:
            # Default to overview if no specific category
            overview_content.append(para)
    
    sections['overview'] = '\n\n'.join(overview_content) if overview_content else "System design analysis in progress."
    sections['architecture'] = '\n\n'.join(architecture_content) if architecture_content else "Architecture details will be provided."
    sections['components'] = '\n\n'.join(components_content) if components_content else "Component breakdown will be discussed."
    sections['technology_stack'] = '\n\n'.join(tech_content) if tech_content else "Technology recommendations will be provided."
    sections['scalability'] = '\n\n'.join(scalability_content) if scalability_content else "Scalability strategies will be covered."
    sections['trade_offs'] = '\n\n'.join(tradeoffs_content) if tradeoffs_content else "Trade-offs will be analyzed."
    
    return sections

CLARIFYING_QUESTIONS_PROMPT = """You are a senior system design expert. A user wants to design: {user_input}

Your task is to ask 5-7 essential clarifying questions to understand the requirements better. Focus on:

1. Scale and users (How many users? Geographic distribution?)
2. Core functionality (What are the main features?)
3. Performance requirements (Latency, throughput expectations?)
4. Data requirements (What data to store? How much?)
5. Integration needs (External systems, APIs?)
6. Constraints (Budget, timeline, existing tech stack?)
7. Non-functional requirements (Security, compliance, availability?)

Format your questions clearly and concisely. Number each question. Make them specific to the system they want to design.

Do not provide any design solutions yet - only ask questions to gather requirements.
"""

FINAL_DESIGN_PROMPT = """You are a senior system design expert. Based on the following information, create a comprehensive system design:

Original Request: {user_input}

Clarifying Questions Asked:
{clarifying_questions}

User's Answers:
{user_answers}

Now create a complete system design with these sections:

## Overview
Brief system summary based on requirements

## Architecture
```mermaid
graph TD
    A[Component A] --> B[Component B]
    B --> C[Component C]
```

## Components
- Component 1: Purpose and functionality
- Component 2: Purpose and functionality

## Technology Stack
- Frontend: Technology choice with reasoning
- Backend: Technology choice with reasoning
- Database: Technology choice with reasoning

## Scalability
Key scaling strategies based on requirements

## Trade-offs
Main considerations and alternative approaches

Ensure the design addresses all the requirements gathered from the clarifying questions.
"""

@app.post("/clarify")
async def get_clarifying_questions(request: ClarifyingRequest):
    # Generate unique request ID for tracking
    request_id = f"clarify_{int(time.time())}_{hash(request.query) % 10000}"
    start_time = time.time()
    
    logger.info(f"[{request_id}] Clarifying questions request received")
    logger.info(f"[{request_id}] Query: {request.query[:100]}{'...' if len(request.query) > 100 else ''}")
    
    prompt = CLARIFYING_QUESTIONS_PROMPT.format(user_input=request.query)
    
    # Initialize the Gemini model
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    def generate_questions_stream():
        try:
            logger.info(f"[{request_id}] Starting clarifying questions generation...")
            ai_start = time.time()
            
            # Generate clarifying questions
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                )
            )
            
            ai_generation_time = time.time() - ai_start
            logger.info(f"[{request_id}] Questions generated in {ai_generation_time:.2f}s")
            
            # Stream the questions as plain text
            questions_text = response.text
            
            # Send content in chunks for streaming effect
            chunk_size = 50
            for i in range(0, len(questions_text), chunk_size):
                chunk = questions_text[i:i + chunk_size]
                data = json.dumps({"content": chunk})
                yield f"data: {data}\n\n"
                time.sleep(0.1)  # Small delay for streaming effect
            
            # Send completion signal
            yield f"data: {json.dumps({'done': True})}\n\n"
            
            total_time = time.time() - start_time
            logger.info(f"[{request_id}] ✅ Clarifying questions completed in {total_time:.2f}s")
            
        except Exception as e:
            error_time = time.time() - start_time
            logger.error(f"[{request_id}] ❌ ERROR generating questions after {error_time:.2f}s")
            logger.error(f"[{request_id}] Error details: {str(e)}")
            
            error_data = json.dumps({"error": str(e)})
            yield f"data: {error_data}\n\n"
    
    return StreamingResponse(
        generate_questions_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

@app.post("/design")
async def design(request: FinalDesignRequest):
    # Generate unique request ID for tracking
    request_id = f"design_{int(time.time())}_{hash(request.query) % 10000}"
    start_time = time.time()
    
    logger.info(f"[{request_id}] Final design request received")
    logger.info(f"[{request_id}] Session: {request.sessionId}")
    logger.info(f"[{request_id}] Original query: {request.query[:100]}{'...' if len(request.query) > 100 else ''}")
    
    # Create comprehensive prompt with all gathered information
    prompt = FINAL_DESIGN_PROMPT.format(
        user_input=request.query,
        clarifying_questions=request.clarifyingQuestions,
        user_answers=request.userAnswers
    )
    
    # Initialize the Gemini model
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    def generate_stream():
        sections_sent = 0
        ai_generation_time = 0
        parsing_time = 0
        streaming_start_time = time.time()
        
        try:
            logger.info(f"[{request_id}] Starting AI content generation...")
            ai_start = time.time()
            
            # Generate complete response first
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
        temperature=0.7,
    )
            )
            
            ai_generation_time = time.time() - ai_start
            logger.info(f"[{request_id}] AI generation completed in {ai_generation_time:.2f}s")
            logger.info(f"[{request_id}] Response length: {len(response.text)} characters")
            
            # Parse response into sections
            parsing_start = time.time()
            full_text = response.text
            sections = parse_response_sections(full_text)
            parsing_time = time.time() - parsing_start
            
            logger.info(f"[{request_id}] Response parsed into {len(sections)} sections in {parsing_time:.2f}s")
            logger.info(f"[{request_id}] Sections: {list(sections.keys())}")
            
            # Send sections one by one with delay for visual effect
            logger.info(f"[{request_id}] Starting section streaming...")
            
            for section_name, content in sections.items():
                section_start = time.time()
                
                data = json.dumps({
                    "section": section_name,
                    "content": content
                })
                
                yield f"data: {data}\n\n"
                sections_sent += 1
                
                section_time = time.time() - section_start
                logger.info(f"[{request_id}] Section '{section_name}' streamed ({len(content)} chars) in {section_time:.3f}s")
                
                time.sleep(0.5)  # Small delay between sections
            
            # Send completion signal
            completion_data = json.dumps({'done': True})
            yield f"data: {completion_data}\n\n"
            
            total_streaming_time = time.time() - streaming_start_time
            total_request_time = time.time() - start_time
            
            logger.info(f"[{request_id}] ✅ STREAMING COMPLETED SUCCESSFULLY")
            logger.info(f"[{request_id}] Performance Summary:")
            logger.info(f"[{request_id}]   - AI Generation: {ai_generation_time:.2f}s")
            logger.info(f"[{request_id}]   - Response Parsing: {parsing_time:.3f}s")
            logger.info(f"[{request_id}]   - Section Streaming: {total_streaming_time:.2f}s")
            logger.info(f"[{request_id}]   - Total Request Time: {total_request_time:.2f}s")
            logger.info(f"[{request_id}]   - Sections Sent: {sections_sent}/{len(sections)}")
            logger.info(f"[{request_id}] Response fully delivered to client")
            
        except Exception as e:
            error_time = time.time() - start_time
            logger.error(f"[{request_id}] ❌ ERROR during streaming after {error_time:.2f}s")
            logger.error(f"[{request_id}] Error details: {str(e)}")
            logger.error(f"[{request_id}] Sections sent before error: {sections_sent}")
            
            error_data = json.dumps({"error": str(e)})
            yield f"data: {error_data}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

@app.on_event("startup")
async def startup_event():
    logger.info("🚀 System Design AI Server Starting Up")
    logger.info(f"📅 Server started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("🔧 Configuration:")
    logger.info(f"   - Google AI API Key: {'✅ Configured' if os.getenv('GOOGLE_API_KEY') else '❌ Missing'}")
    logger.info(f"   - Model: gemini-2.5-flash")
    logger.info(f"   - CORS: Enabled for all origins")
    logger.info("🌐 Server ready to handle system design requests")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("🛑 System Design AI Server Shutting Down")
    logger.info(f"📅 Server stopped at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Note: Server startup is handled by ../run.py
# This allows for better project structure and configuration management