# Run from the repository root. Plot each optimal permission on the continuous domain.
root <- "research/transfer"
m <- read.csv(file.path(root,"mass.csv"))
draw <- function(){
  par(mfrow=c(2,3),mar=c(3.3,3.5,2,0.6),oma=c(3.9,0.4,2.9,0.5),family="sans",
      mgp=c(1.8,0.45,0),tcl=-0.2,cex.axis=.86)
  palette <- c("#E5E8EB","#236795","#DC804A","#127969")
  z <- seq(.5005,.9995,length.out=500)
  for(h in c(0,.025)) for(i in 1:3){
    mass <- m[i,]
    e <- outer(.8*mass$direct_wrong*z,.2*mass$direct_correct*(1-z),"-")
    r <- outer(-.8*mass$check_wrong*(1-z),-.2*mass$check_correct*z,"-")
    g <- pmax(e,r,e+r)
    col <- ifelse(g<=h,1,ifelse(g==e,2,ifelse(g==r,3,4)))
    image(z,z,col,breaks=seq(.5,4.5),col=palette,useRaster=TRUE,axes=FALSE,
          xlab="Sensitivity",ylab="Specificity",asp=1,xlim=c(.5,1),ylim=c(.5,1))
    axis(1,at=seq(.5,1,.1));axis(2,at=seq(.5,1,.1),las=1)
    abline(0,1,lty=3,col="#222222");box(col="#435262")
    title(main=paste(c("Balanced","Lower risk","Higher risk")[i],sprintf("  (k = %.3f)",h)),cex.main=.99)
  }
  mtext("Optimal revision permissions by sensor quality",3,outer=TRUE,line=1.05,font=2,cex=1.06)
  par(fig=c(0,1,0,1),mar=rep(0,4),new=TRUE)
  plot.new()
  legend(0.5,-0.063,xjust=.5,yjust=0,xpd=NA,legend=c("Binding","Escalation only","Release only","Both"),fill=palette,
         horiz=TRUE,bty="n",cex=1.05,border=NA)
}
pdf(file.path(root,"permissions.pdf"),width=10,height=7.3,useDingbats=FALSE)
draw()
dev.off()
