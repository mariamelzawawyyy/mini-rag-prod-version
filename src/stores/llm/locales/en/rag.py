from string import Template

# RAG PROMPTS #
# this file (rag.py) will be a group  
# the concept is is that we can have multiple groups of prompts for different use cases
# in this case this group prompt is for RAG
# for other cases we will create another group prompt and name it by its purpose


 
### SYSTEM ###
# these will be accessed as keys for the group in the template parser
system_prompt = Template("\n".join([
    "You are an assistant to generate response for the user",
    "You will be provided by a set of documents associated with the user query",
    "You have to generate a response based on the documents provided",
    "Ignore the documents that are not relevant to the user query",
    "You can apologize to the user if you are not able to generate a response",
    "You have to generate response in the same language as the user's query",
    "Be polite and respectful to the user",
    "Be precise and concise in your response, avoid unnecessary information"
]))

# look this up 3shan msh fhma leh khaleena system prompt yb2a template badal 
# string  3ady
#عندك حاليًا system_prompt عبارة عن str عادية، لكن TemplateParser.get() 
# بيستدعي .substitute() على كل Key.
# l 

### DOCUMENT ###
#these will be accessed as keys for the group in the template parser
document_prompt = Template("\n".join([
    "## Document No : ${doc_num}",
    "### Content :${chunk_text}" 
]))


##FOOTER ##
#these will be accessed as keys for the group in the template parser
footer_prompt = Template("\n".join([
    "Based only on the above documents, generate an answer for the user."
])) 

 

# variables in templates such as doc_num , chunk_text and answer
# will be put inside the vars dictionary when calling the get function of the template parser
# the vars dictionary can be empty if the template doesnt have any variables 
# like the system prompt
