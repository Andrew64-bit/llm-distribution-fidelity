#include "llama.h"
#include <fstream>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>
#include <cmath>
#include <cstdint>
static std::string read(const std::string &f) {
    std::ifstream in(f,std::ios::binary);
    if(!in) throw std::runtime_error("cannot read "+f);
    return {std::istreambuf_iterator<char>(in), {}};
}
static std::string hex(const std::string&s) {
    static const char *d="0123456789abcdef";
    std::string out;
    for(unsigned char c:s){out+=d[c>>4];out+=d[c&15];}
    return out;
}
static std::string piece(const llama_vocab*v,llama_token id){
    char small[256];
    int n=llama_token_to_piece(v,id,small,sizeof(small),0,false);
    if(n>=0)return std::string(small,n);
    std::vector<char> big(-n);
    n=llama_token_to_piece(v,id,big.data(),big.size(),0,false);
    if(n<0)throw std::runtime_error("piece too long");
    return std::string(big.data(),n);
}
int main(int argc,char **argv){
    if(argc<4){std::cerr<<"usage extract GGUF out-dir rendered-prefix ...\n";return 2;}
    try{
        std::string out=argv[2];
        if(!std::filesystem::create_directory(out))throw std::runtime_error("output exists or invalid");
        llama_backend_init();
        auto mp=llama_model_default_params();
        mp.n_gpu_layers=999;
        auto model=llama_model_load_from_file(argv[1],mp);
        if(!model)throw std::runtime_error("load failed");
        auto v=llama_model_get_vocab(model);
        int nv=llama_vocab_n_tokens(v);
        std::ofstream vocab(out+"/vocab.tsv");
        vocab<<"id\tcontrol\teog\tpiece_hex\n";
        for(int i=0;i<nv;i++)vocab<<i<<"\t"<<llama_vocab_is_control(v,i)<<"\t"<<llama_vocab_is_eog(v,i)<<"\t"<<hex(piece(v,i))<<"\n";
        vocab.close();
        std::ofstream meta(out+"/runtime.txt");
        meta<<"n_vocab "<<nv<<"\nadd_bos "<<llama_vocab_get_add_bos(v)<<"\nadd_eos "<<llama_vocab_get_add_eos(v)<<"\nbos "<<llama_vocab_bos(v)<<"\n";
        meta.close();
        for(int p=3;p<argc;p++){
            auto s=read(argv[p]);
            auto stem=std::filesystem::path(argv[p]).stem().string();
            // The Ollama tokenizer route adds special tokens; if prefix already
            // starts in textual BOS and tokenizer auto-adds BOS, strip it first.
            auto bos_piece=std::string(llama_vocab_get_text(v,llama_vocab_bos(v)));
            bool removed=false;
            if(llama_vocab_get_add_bos(v)&&s.rfind(bos_piece,0)==0){s.erase(0,bos_piece.size());removed=true;}
            int n=llama_tokenize(v,s.data(),s.size(),nullptr,0,true,true);
            if(n>=0)throw std::runtime_error("unexpected sizing");
            std::vector<llama_token> ids(-n);
            n=llama_tokenize(v,s.data(),s.size(),ids.data(),ids.size(),true,true);
            if(n<1||n>1024)throw std::runtime_error("input size invalid");
            ids.resize(n);
            auto cp=llama_context_default_params();
            cp.samplers=nullptr;cp.n_samplers=0;
            cp.n_ctx=1024;cp.n_batch=1024;cp.n_ubatch=512;cp.n_seq_max=1;cp.n_threads=4;cp.n_threads_batch=4;
            auto ctx=llama_init_from_model(model,cp);
            if(!ctx)throw std::runtime_error("context failed");
            auto batch=llama_batch_get_one(ids.data(),ids.size());
            std::vector<int8_t> output_flags(ids.size(),0);output_flags.back()=1;batch.logits=output_flags.data();
            if(llama_decode(ctx,batch)!=0)throw std::runtime_error("decode failed");
            // No sampler/processor or grammar constructed. Read final prompt's raw output logits.
            float *z=llama_get_logits_ith(ctx,-1);
            if(!z)throw std::runtime_error("no logits");
            for(int i=0;i<nv;i++)if(!std::isfinite(z[i]))throw std::runtime_error("nonfinite logit");
            std::ofstream logit(out+"/"+stem+".f32",std::ios::binary);
            logit.write(reinterpret_cast<char*>(z),nv*sizeof(float));logit.close();
            std::ofstream tokens(out+"/"+stem+".tokens");
            for(auto id:ids)tokens<<id<<"\n";tokens.close();
            std::ofstream info(out+"/"+stem+".info");info<<"tokens "<<n<<"\nremoved_text_bos "<<removed<<"\n";info.close();
            std::cout<<stem<<" N="<<n<<" vocabulary="<<nv<<std::endl;
            llama_free(ctx);
        }
        llama_model_free(model);llama_backend_free();
    }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}
}
