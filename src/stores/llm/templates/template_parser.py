import os

# we are building a multilingual template parser from scratch and has 
# error tolerance 
class TemplateParser:
    def __init__(self, language : str = None , default_language = 'en'):
        # first thing we will do is to get the directory name this file lives in 
        # which is the stores/llm
        self.current_path = os.path.dirname(os.path.abspath(__file__))
        # if the user didnt choose a language we will set default language
        # to be english 
        self.default_language = default_language
 
        self.language = None
        self.set_language(language=language)

    def set_language(self, language : str): # define a function to set language
                                           # so we can easily use it in runtime to
                                           # change the language 
                                           # -> look this up <- 
        if not language :
            return None
        language_path = os.path.join(self.current_path,"locales",language)  
        # we will make sure we have a directory for this language 
        if os.path.exists(language_path):
            self.language = language
        else :
            self.language = self.default_language   


    def get(self , group: str , key: str , vars: dict={}):
        if not group or not key:
            return None

        # first thing we need to do is enna nwsl lel group elly howa (rag.py)
        group_path = os.path.join(self.current_path,"locales",self.language,
                                  group+".py") 
        targeted_language  = self.language
        if not os.path.exists(group_path):
           group_path = os.path.join(self.current_path,"locales",
                                          self.default_language,
                                              group+".py")
           targeted_language = self.default_language
        if not os.path.exists(group_path):
            return None

        # law l2ena el group path f3ln mawgood
        # next step is import group module
        # -> Note <-  
        # in python there is an option to import during RUNTIME
        # Y3ny msh dymn lazm a3ml import foo2 bas f awl el file 
        # momkn 3ady lma elbernamg ykoon shaghal a3ml import lel module elly 3ayzah f ay wa2t

        #import group module
        # -> note <-
        # __import__ is called a duck function 3shan btbd2 b two underscores w tnthy b
        # two underscores or magic method
        module = __import__(f"stores.llm.templates.locales.{targeted_language}.{group}",
                            fromlist=[group])  
        # 3shan fy el runtime momkn a2ool 3yza a3ml import l module mo3yn tany
        # bas m3mlsh el7war da kter da bas f 7agat mo3yna 
        # msh fhma asln look it up 


        # next step 3yzeen ngeeb el key mn el module da
        if not module:
            return None
                       # get-attribute  
        key_attribute = getattr(module, key, None)   
        # da hygebly

        return key_attribute.substitute(vars)
    
