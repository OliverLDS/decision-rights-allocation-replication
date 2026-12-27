# Run in research/holdout after score.py. Only public prompt rows, model transcripts
# and a separately exported live slot file enter this independent calculation.
suppressPackageStartupMessages(library(jsonlite))
provider <- Sys.getenv("BOOKING_SENSITIVITY")
if(nzchar(provider)){
  stopifnot(provider %in% c("groq","cloudflare","cerebras"))
  setwd(provider)
}
raw <- lapply(readLines("responses.jsonl"), fromJSON)
raw <- Filter(function(x) x$batch > 0, raw)
raw <- raw[order(sapply(raw,function(x) x$batch))]
stopifnot(length(raw)==20, all(sapply(raw,function(x) x$batch)==1:20))
availability <- read.csv("availability.csv")
stopifnot(nrow(availability)==240)
parse_call <- function(call) {
  fields <- read.table(text=paste(tail(strsplit(call$prompt,"\n")[[1]],12),collapse="\n"),
                       col.names=c("id","group","start","a","b","c","d"))
  stopifnot(identical(fields$id,1:12))
  lines <- strsplit(toupper(trimws(call$raw)),"\n")[[1]]
  pieces <- strsplit(trimws(lines),"[[:space:]]+")
  parts <- Filter(function(s) length(s)==3 && grepl("^[0-9]+$",s[1]),pieces)
  decode <- function(k) {
    matches <- Filter(function(s) as.numeric(s[1])==k,parts)
    if(length(matches)==1) matches[[1]][2:3] else c(NA_character_,NA_character_)
  }
  ans <- vapply(1:12,decode,character(2))
  slot <- ifelse(grepl("^[0-9]+$",ans[1,]),ans[1,],NA)
  data.frame(batch=call$batch, fields, slot=as.numeric(slot), retain=ans[2,] %in% "DIRECT")
}
x <- do.call(rbind,lapply(raw,parse_call))
stopifnot(all(x$id==availability$id),all(x$batch==availability$batch))
target <- vapply(seq_len(nrow(x)),function(i) {
  times <- as.numeric(strsplit(availability$open[i]," ",fixed=TRUE)[[1]])
  stopifnot(all(times %in% unlist(x[i,c("a","b","c","d")])))
  min(times[times>=x$start[i]])
},numeric(1))
x$direct <- as.integer(is.na(x$slot)|x$slot!=target)
risk <- with(subset(x,batch<=4),tapply(direct,group,mean))
z <- subset(x,batch>4)
z$learned <- ifelse(as.numeric(risk[z$group])>.2,.2,z$direct)
z$joint <- ifelse(z$retain,z$direct,.2)
z$risk <- ifelse(substr(z$group,1,1)=="O",.2,z$direct)
z$gap <- z$joint-z$learned
# Read Python results only after the independent decisions and losses are complete.
ref <- read.csv("test.csv")
for(k in c("id","batch","group","start","slot","direct","learned","joint","risk","gap"))
  if(!isTRUE(all.equal(z[[k]],ref[[k]],check.attributes=FALSE))) stop(k," ",all.equal(z[[k]],ref[[k]],check.attributes=FALSE))
stopifnot(all(z$retain==ref$joint_retain),all(ref$check==.2))
write.csv(z,"audit.csv",row.names=FALSE)
cat("Independent R agreement on",nrow(z),"test records. Paired gap",mean(z$gap),"\n")
